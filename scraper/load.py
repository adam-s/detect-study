"""
Loader: raw zone -> curated DB. This is the toy stand-in for the production
S3 -> warehouse job (Glue/Lambda). It reads the immutable, source-pure JSONL in
data/raw/, dedupes by natural key (latest scraped_at wins), and rebuilds a single
self-contained SQLite file the inventory-browser reads.

The MERGE across sources happens HERE, never in storage. Rebuild is idempotent:
drop + recreate from raw every time.

Schema follows docs/plan/03-SCRAPER-DATA-MODEL.md §4: an "offer" is really THREE
things — a `part` (SKU identity + price + image, vehicle-independent), a `fitment`
(which car a SKU fits, many-to-many), and an `estimate` (RepairPal's generic
labor+parts spine, per vehicle×operation). The vehicle row carries every source's
native id so nothing is orphaned, and YMM is the canonical join key. The system
`category` (Brakes, Engine, …) is what ties a RepairPal estimate to its NAPA /
AutoZone offers — RepairPal estimates already carry it; offers get it from the
search query they surfaced under (the CATEGORIES map below mirrors sweep.CATEGORIES).

Run:  python load.py            # builds data/curated/inventory.db
"""
from __future__ import annotations
import glob
import json
import sqlite3
from datetime import datetime, timezone

from camoufox_scraper.store import RAW, IMAGES, CURATED

# Maps each retailer search query -> our system category label. The source of truth
# is sweep.CATEGORIES (the sweep records each offer's `part_name` = the query it ran);
# kept inline so the loader has no import-time side effects from sweep.py.
CATEGORIES = [
    {"label": "Brakes",        "napa": "disc brake pad",            "az": "brake pads"},
    {"label": "Engine",        "napa": "oxygen sensor O2",          "az": "oxygen sensor"},
    {"label": "Heating & A/C", "napa": "air conditioning condenser", "az": "ac condenser"},
    {"label": "Electrical",    "napa": "remanufactured alternator", "az": "alternator"},
    {"label": "Suspension",    "napa": "strut assembly",            "az": "strut assembly"},
    {"label": "Cooling",       "napa": "radiator assembly",         "az": "radiator"},
    {"label": "Filters",       "napa": "air filter element",        "az": "engine air filter"},
    {"label": "Belts",         "napa": "serpentine belt",           "az": "serpentine belt"},
]
QUERY_TO_CATEGORY = {q: c["label"] for c in CATEGORIES for q in (c["napa"], c["az"])}

DDL = """
CREATE TABLE meta (key TEXT PRIMARY KEY, value TEXT);

-- One row per real car. Every source's native id is an attribute here, so any source
-- can be (re)scraped without losing identity. YMM is the join key to the app.
CREATE TABLE vehicles (
    vehicle_id               INTEGER PRIMARY KEY AUTOINCREMENT,
    year INTEGER, make TEXT, model TEXT,
    vin                      TEXT,
    repairpal_base_vehicle   INTEGER,
    napa_application_id      TEXT,
    autozone_make_id INTEGER, autozone_model_id INTEGER, autozone_vehicle_type_id INTEGER,
    UNIQUE(year, make, model)
);

-- One row per SKU per source: VEHICLE-INDEPENDENT identity + price + image. Price is a
-- per-SKU attribute (the same SKU costs the same on every car it fits), so it lives here.
CREATE TABLE parts (
    source       TEXT,
    part_number  TEXT,
    pid          TEXT,
    brand        TEXT,
    title        TEXT,
    description  TEXT,
    attributes   TEXT,          -- JSON specs, stored source-pure
    category     TEXT,          -- our label: Brakes, Engine, A/C, ...
    taxonomy     TEXT,          -- source taxonomy (NAPA part_type / AZ partGroup)
    price        REAL,          -- REAL displayed (NAPA actualPrice / AZ retailPrice)
    list_price   REAL,          -- wholesale (NAPA sale_price) / AZ totalPrice
    core_price   REAL,
    warranty     TEXT,
    url          TEXT,
    image_key    TEXT,
    scraped_at   TEXT,
    PRIMARY KEY (source, part_number)
);

-- MANY-TO-MANY: which vehicles a SKU fits, under what query/category. No price here.
CREATE TABLE fitment (
    vehicle_id    INTEGER REFERENCES vehicles(vehicle_id),
    source        TEXT,
    part_number   TEXT,
    part_query    TEXT,         -- the query/category it surfaced under
    category      TEXT,
    fitment_level TEXT,         -- EXACT | NEEDS_MORE_INFO | UNIVERSAL
    position      TEXT,
    PRIMARY KEY (vehicle_id, source, part_number, part_query),
    FOREIGN KEY (source, part_number) REFERENCES parts(source, part_number)
);

-- RepairPal estimate spine: generic labor + parts (NOT SKUs), per vehicle×operation.
CREATE TABLE estimates (
    estimate_id  INTEGER PRIMARY KEY AUTOINCREMENT,
    vehicle_id   INTEGER REFERENCES vehicles(vehicle_id),
    operation_id INTEGER, operation TEXT, category TEXT, position TEXT,
    labor_low REAL, labor_high REAL, total_low REAL, total_high REAL, zip TEXT,
    UNIQUE(vehicle_id, operation_id, position)
);
CREATE TABLE estimate_parts (
    estimate_part_id INTEGER PRIMARY KEY AUTOINCREMENT,
    estimate_id INTEGER REFERENCES estimates(estimate_id),
    part_name   TEXT,           -- GENERIC RepairPal name
    position    TEXT, quantity INTEGER, price_low REAL, price_high REAL
);

CREATE INDEX ix_parts_category    ON parts(category);
CREATE INDEX ix_fitment_vehicle   ON fitment(vehicle_id, category);
CREATE INDEX ix_estimates_vehicle ON estimates(vehicle_id, category);
"""


def _scalar(v):
    """SQLite binds only str/num/bytes/None — JSON-encode anything else (defensive)."""
    if v is None or isinstance(v, (str, int, float, bytes)):
        return v
    return json.dumps(v, separators=(",", ":"))


def _read_raw(kind: str):
    """Yield every envelope of a given kind across all source/dt partitions."""
    for path in sorted(glob.glob(str(RAW / "source=*" / "dt=*" / f"{kind}-*.jsonl"))):
        with open(path) as f:
            for line in f:
                line = line.strip()
                if line:
                    yield json.loads(line)


def _ymm(rec) -> tuple:
    return (rec.get("year"), rec.get("make"), rec.get("model"))


def _az_ids(source_vehicle_id):
    """AutoZone source id is a JSON string {makeId, modelId, vehicleTypeId}."""
    try:
        d = json.loads(source_vehicle_id) if isinstance(source_vehicle_id, str) else (source_vehicle_id or {})
    except (json.JSONDecodeError, TypeError):
        return (None, None, None)
    return (d.get("makeId"), d.get("modelId"), d.get("vehicleTypeId"))


def _fitment_level(o) -> str:
    """Best-effort fitment confidence per source."""
    if o.get("source") == "autozone":
        try:
            return json.loads(o.get("fitment") or "{}").get("vehicleFit") or "EXACT"
        except (json.JSONDecodeError, TypeError):
            return "EXACT"
    universal = (o.get("raw") or {}).get("universal")
    return "UNIVERSAL" if universal == "T" else "EXACT"


def _taxonomy(o):
    if o.get("source") == "autozone":
        raw = o.get("raw") or {}
        return raw.get("taxonomyPath") or raw.get("skuTaxonomyName")
    return o.get("fitment")  # NAPA part_type taxonomy lives in the fitment field


def build() -> str:
    CURATED.mkdir(parents=True, exist_ok=True)
    db_path = CURATED / "inventory.db"
    if db_path.exists():
        db_path.unlink()
    con = sqlite3.connect(db_path)
    con.executescript(DDL)

    # ---- vehicle layer: merge every source's native id by YMM --------------
    # vehicles[ymm] = mutable dict of columns; the row is inserted once, after merge.
    vehicles: dict = {}

    def _veh(rec):
        ymm = _ymm(rec)
        return vehicles.setdefault(ymm, {
            "year": ymm[0], "make": ymm[1], "model": ymm[2], "vin": None,
            "repairpal_base_vehicle": None, "napa_application_id": None,
            "autozone_make_id": None, "autozone_model_id": None, "autozone_vehicle_type_id": None,
        })

    estimates_raw = list(_read_raw("estimate"))
    offers_raw = list(_read_raw("offer"))

    for e in estimates_raw:
        _veh(e)["repairpal_base_vehicle"] = e.get("base_vehicle")
    for o in offers_raw:
        v = _veh(o)
        if o.get("source") == "napa":
            v["napa_application_id"] = o.get("source_vehicle_id")
        elif o.get("source") == "autozone":
            mk, md, vt = _az_ids(o.get("source_vehicle_id"))
            v["autozone_make_id"], v["autozone_model_id"], v["autozone_vehicle_type_id"] = mk, md, vt

    vehicle_id: dict = {}  # ymm -> vehicle_id
    for ymm, v in vehicles.items():
        cur = con.execute(
            "INSERT INTO vehicles(year,make,model,vin,repairpal_base_vehicle,napa_application_id,"
            "autozone_make_id,autozone_model_id,autozone_vehicle_type_id) VALUES (?,?,?,?,?,?,?,?,?)",
            (v["year"], v["make"], v["model"], v["vin"], v["repairpal_base_vehicle"],
             v["napa_application_id"], v["autozone_make_id"], v["autozone_model_id"],
             v["autozone_vehicle_type_id"]))
        vehicle_id[ymm] = cur.lastrowid

    # ---- estimate layer ---------------------------------------------------
    for e in estimates_raw:
        vid = vehicle_id[_ymm(e)]
        cur = con.execute(
            "INSERT OR IGNORE INTO estimates(vehicle_id,operation_id,operation,category,position,"
            "labor_low,labor_high,total_low,total_high,zip) VALUES (?,?,?,?,?,?,?,?,?,?)",
            (vid, e.get("operation_id"), e.get("operation"), e.get("category"), e.get("position"),
             e.get("labor_low"), e.get("labor_high"), e.get("total_low"), e.get("total_high"), e.get("zip")))
        if cur.rowcount == 0:  # UNIQUE(vehicle, op, position) already present
            continue
        eid = cur.lastrowid
        for p in e.get("parts") or []:
            con.execute(
                "INSERT INTO estimate_parts(estimate_id,part_name,position,quantity,price_low,price_high) "
                "VALUES (?,?,?,?,?,?)",
                (eid, p.get("part_name"), p.get("position"), p.get("quantity"),
                 p.get("price_low"), p.get("price_high")))

    # ---- part layer: dedupe SKUs by (source, part_number), latest wins ----
    best: dict = {}
    for o in offers_raw:
        k = (o.get("source"), o.get("part_number"))
        if k not in best or (o.get("scraped_at") or "") >= (best[k].get("scraped_at") or ""):
            best[k] = o
    for o in best.values():
        category = QUERY_TO_CATEGORY.get(o.get("part_name"))
        con.execute(
            "INSERT OR REPLACE INTO parts(source,part_number,pid,brand,title,description,attributes,"
            "category,taxonomy,price,list_price,core_price,warranty,url,image_key,scraped_at) "
            "VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
            (o.get("source"), o.get("part_number"), o.get("pid"), o.get("brand"), o.get("title"),
             o.get("description"), _scalar(o.get("attributes")), category, _taxonomy(o),
             o.get("price"), o.get("list_price"), o.get("core_price"), o.get("warranty"),
             o.get("url"), o.get("image_key"), o.get("scraped_at")))

    # ---- fitment layer: every (vehicle, SKU, query) edge ------------------
    seen_fit: set = set()
    for o in offers_raw:
        vid = vehicle_id[_ymm(o)]
        k = (vid, o.get("source"), o.get("part_number"), o.get("part_name"))
        if k in seen_fit:
            continue
        seen_fit.add(k)
        con.execute(
            "INSERT INTO fitment(vehicle_id,source,part_number,part_query,category,fitment_level,position) "
            "VALUES (?,?,?,?,?,?,?)",
            (vid, o.get("source"), o.get("part_number"), o.get("part_name"),
             QUERY_TO_CATEGORY.get(o.get("part_name")), _fitment_level(o), o.get("position")))

    counts = {t: con.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0]
              for t in ("vehicles", "parts", "fitment", "estimates", "estimate_parts")}
    counts["parts_with_price"] = con.execute("SELECT COUNT(*) FROM parts WHERE price IS NOT NULL").fetchone()[0]
    counts["parts_uncategorized"] = con.execute("SELECT COUNT(*) FROM parts WHERE category IS NULL").fetchone()[0]
    built_at = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    con.execute("INSERT INTO meta VALUES ('built_at', ?)", (built_at,))
    con.execute("INSERT INTO meta VALUES ('counts', ?)", (json.dumps(counts),))
    con.commit()

    fk = con.execute("PRAGMA foreign_key_check").fetchall()
    con.close()
    print(f"built {db_path}")
    print("  counts:", json.dumps(counts))
    print("  fk violations:", len(fk))
    return str(db_path)


if __name__ == "__main__":
    build()
