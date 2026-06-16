"""
Full sweep: 5 cars x a RANGE of part categories x 3 sources.

The cars mirror the backend seed set (backend/app/seed.py): the same five vehicles
the study system carries, so the scraped estimates/offers line up with the cars the
extension is opened against. The categories span brakes, engine, A/C, electrical,
suspension, cooling, filters and belts — each one is a RepairPal operation to match
(by name) plus a retailer search query for NAPA and AutoZone.

Raw records are keyed by canonical YMM + the SOURCE-NATIVE vehicle id (never a
RepairPal id borrowed across sources), and carry the full source payload under `raw`.
Each offer captures identity + description + price + image; AutoZone prices EVERY
offer in one batched call; NAPA's displayed price comes from the PDP under the
long-backoff throttle strategy below.

HTTP phase (RepairPal estimates, NAPA fitment offers) needs no browser; browser
phases (AutoZone shelf+price, NAPA PDP price) use Camoufox. Emits:
  1. the IMMUTABLE RAW ZONE via store.RawWriter (data/raw/source=…/dt=…/*.jsonl +
     image sidecars) — run load.py to fold it into data/curated/inventory.db.
  2. sweep_results.json — a human-readable run summary (successes AND failures).

NAPA real (displayed) price comes from the PDP behind Cloudflare, and NAPA throttles
a residential IP to only ~6 PDP reads before clamping (IP reputation is the dominant
gate — headless or not). So the NAPA PDP phase reads in small BATCHES under that
threshold, recycles the browser per batch, sleeps a COOLDOWN between batches to let
the clamp reset, and RETRIES the misses over several ROUNDS until covered.

Env:
  SWEEP_HEADLESS=1   true headless (Mac) / virtual (Linux); else "auto" (headed on Mac).
  SWEEP_SOURCES      which tier(s) to run (default "all"):
                       http      – no-browser only (RepairPal + NAPA fitment)
                       autozone  – HTTP + AutoZone browser phase
                       napa      – HTTP + NAPA PDP price phase (skip AutoZone)
                       all       – everything
  SWEEP_AZ_DETAILS=1 also visit each AutoZone PDP for featuresAndBenefits (the
                     marketing description the shelf omits). Off by default — it is
                     one page-nav per SKU and invites DataDome throttling.
  NAPA_BATCH=5       PDP reads per browser session (keep under the IP clamp ~6).
  NAPA_COOLDOWN=180  seconds to sleep between batches (let the IP clamp reset).
  NAPA_ROUNDS=4      how many times to retry the still-missing cells.
"""
import json
import os
import random
import time
import traceback
from camoufox_scraper import Browser, Vehicle, repairpal, napa, autozone, store

HEADLESS = True if os.environ.get("SWEEP_HEADLESS") == "1" else "auto"
SOURCES = os.environ.get("SWEEP_SOURCES", "all")
HTTP_ONLY = SOURCES == "http"
RUN_AZ = SOURCES in ("all", "autozone")
RUN_NAPA_PDP = SOURCES in ("all", "napa")
AZ_DETAILS = os.environ.get("SWEEP_AZ_DETAILS") == "1"
NAPA_BATCH = int(os.environ.get("NAPA_BATCH", "5"))
NAPA_COOLDOWN = float(os.environ.get("NAPA_COOLDOWN", "180"))
NAPA_ROUNDS = int(os.environ.get("NAPA_ROUNDS", "4"))
ZIP = "90001"

# Catalog make spellings differ from the shop's shorthand — the seed stores "VW", but
# both RepairPal and NAPA index it as "Volkswagen". Normalize on the way in.
MAKE_ALIASES = {"VW": "Volkswagen"}


def car(year, make, model):
    return Vehicle(year, MAKE_ALIASES.get(make, make), model)


# The five cars from backend/app/seed.py (year, make, model).
CARS = [
    car(2016, "Honda", "Civic"),
    car(2014, "Ford", "F-150"),
    car(2018, "Toyota", "Camry"),
    car(2015, "Subaru", "Outback"),
    car(2017, "VW", "Jetta"),
]

# The range of parts. Each category names:
#   rp    – candidate substrings to match a RepairPal operation by name (first hit wins)
#   napa  – the NAPA catalog search query. NAPA's genpt keyword search hits a
#           MERCHANDISING REDIRECT on generic terms ("brake pad", "alternator" → 0
#           docs); only specific multi-word part-type phrases resolve. These phrases
#           are the validated ones (cf. detect-mech-issues/napa data/crosswalk.json),
#           e.g. Alternator → "remanufactured alternator", A/C → "air conditioning
#           condenser". All eight below return fitment offers.
#   az    – the AutoZone shelf search query (free-text, permissive)
CATEGORIES = [
    {"label": "Brakes",        "rp": ["brake pad and rotor", "brake pad"],          "napa": "disc brake pad",           "az": "brake pads"},
    {"label": "Engine",        "rp": ["oxygen sensor", "spark plug"],               "napa": "oxygen sensor O2",         "az": "oxygen sensor"},
    {"label": "Heating & A/C", "rp": ["ac condenser", "ac compressor"],             "napa": "air conditioning condenser", "az": "ac condenser"},
    {"label": "Electrical",    "rp": ["alternator"],                                "napa": "remanufactured alternator", "az": "alternator"},
    {"label": "Suspension",    "rp": ["strut assembly", "shock", "control arm"],    "napa": "strut assembly",           "az": "strut assembly"},
    {"label": "Cooling",       "rp": ["radiator"],                                  "napa": "radiator assembly",        "az": "radiator"},
    {"label": "Filters",       "rp": ["air filter"],                                "napa": "air filter element",       "az": "engine air filter"},
    {"label": "Belts",         "rp": ["serpentine belt", "drive belt"],             "napa": "serpentine belt",          "az": "serpentine belt"},
]

key = lambda v: f"{v.year} {v.make} {v.model}"
results = {}
napa_offers_by_car = {}   # (car, category) -> [Offer]; PDP price filled in browser phase
raw = store.RawWriter()


def safe(fn):
    try:
        return fn(), None
    except Exception as e:
        return None, "".join(traceback.format_exception_only(type(e), e)).strip()[:160]


def match_op(ops, candidates):
    """First RepairPal operation whose name contains any candidate substring."""
    for cand in candidates:
        op = next((o for o in ops if cand in (o.get("name", "")).lower()), None)
        if op:
            return op
    return None


# ---------- HTTP phase (open APIs, no browser) ----------
for v in CARS:
    k = key(v)
    results[k] = {"categories": {}}

    repairpal.resolve(v)
    ops, ops_err = safe(lambda: repairpal.operations(v.base_vehicle) if v.base_vehicle else [])
    ops = ops or []
    napa.resolve(v)
    results[k]["base_vehicle"] = v.base_vehicle
    results[k]["application_id"] = v.application_id
    results[k]["operations"] = len(ops)

    for cat in CATEGORIES:
        clabel = cat["label"]
        cres = results[k]["categories"].setdefault(clabel, {})

        # RepairPal: pick the matching operation, pull its estimate variants.
        def _rp(cat=cat):
            op = match_op(ops, cat["rp"])
            if not op:
                return {"op": None, "estimate_variants": 0}
            est = repairpal.estimates(v, op["id"])
            for e in est:
                raw.write("repairpal", "estimate", store.estimate_record(v, e, op, ZIP))
            return {"op": op["name"], "estimate_variants": len(est),
                    "first_labor": [est[0].labor_low, est[0].labor_high] if est else None,
                    "first_parts": [p.name for p in est[0].parts][:4] if est else []}

        data, err = safe(_rp)
        cres["repairpal"] = data or {"error": err}

        # NAPA: fitment-confirmed offers (genpt sale_price -> list_price; PDP price later).
        def _napa(cat=cat):
            offs = napa.offers(v, cat["napa"], rows=5)
            napa_offers_by_car[(k, clabel)] = offs
            # Persist EVERY offer now (identity + description + list_price). The PDP phase
            # later APPENDS a priced update for the representative offer; raw is
            # append-only + load.py is latest-wins, so a killed PDP phase still leaves
            # all NAPA offers on disk.
            for o in offs:
                raw.write("napa", "offer", store.offer_record(o, v))
            return {"offers": len(offs),
                    "sample": [{"pn": o.part_number, "brand": o.brand, "sale_price": o.list_price}
                               for o in offs[:2]]}

        data, err = safe(_napa)
        cres["napa"] = data or {"error": err}
    print(f"  [http] {k:<22} base={v.base_vehicle} app={v.application_id} ops={len(ops)}", flush=True)


# ---------- AutoZone browser phase: FRESH persona per car (DataDome strategy) ----------
def _car_autozone(v, k):
    with Browser(warm=True, headless=HEADLESS) as b:
        autozone.resolve(b, v)
        for cat in CATEGORIES:
            clabel = cat["label"]

            def _az(cat=cat):
                offs = autozone.offers(b, v, cat["az"], rows=5)
                # Price EVERY offer in ONE DataDome-gated call (comma-separated itemIds).
                pmap, _ = safe(lambda: autozone.prices(b, [o.pid for o in offs if o.pid]))
                pmap = pmap or {}
                npriced = 0
                for o in offs:
                    pr = pmap.get(o.pid or "")
                    if pr:
                        o.price = pr.get("retailPrice") or pr.get("totalPrice")
                        o.list_price = pr.get("totalPrice")
                        o.core_price = pr.get("corePrice")
                        npriced += o.price is not None
                    if AZ_DETAILS and o.url:
                        det, _ = safe(lambda o=o: autozone.details(b, o.url))
                        fb = (det or {}).get("featuresAndBenefits")
                        if fb:
                            o.description = "\n".join(fb) if isinstance(fb, list) else fb
                    raw.write("autozone", "offer", store.offer_record(o, v))
                return {"offers": len(offs), "priced": npriced,
                        "sample": [{"pn": o.part_number, "brand": o.brand, "price": o.price} for o in offs[:2]]}

            data, err = safe(_az)
            results[k]["categories"][clabel]["autozone"] = data or {"error": err}


if RUN_AZ:
    print("\n[autozone] pricing every offer (batched)…", flush=True)
    for v in CARS:
        k = key(v)
        _, cerr = safe(lambda v=v, k=k: _car_autozone(v, k))
        if cerr:
            for cat in CATEGORIES:
                results[k]["categories"][cat["label"]].setdefault("autozone", {"error": cerr})
        cats = results[k]["categories"]
        tot = sum((c.get("autozone") or {}).get("offers", 0) for c in cats.values())
        pr = sum((c.get("autozone") or {}).get("priced", 0) for c in cats.values())
        print(f"  [autozone] {k:<22} {tot} offers, {pr} priced" + (f"  ERR {cerr}" if cerr else ""), flush=True)


# ---------- NAPA PDP price: batched long-backoff (Cloudflare + IP clamp) ----------
# Price EVERY NAPA offer (one PDP read per SKU) — the price-compare across SKUs is the
# point, not just one representative. NAPA throttles ~6 reads/window, so read in BATCHES
# with a COOLDOWN between, recycle the persistent profile per batch, and RETRY the
# misses over several ROUNDS until covered.
def _napa_prices():
    cells = []  # (v, k, clabel, offer) — one per OFFER, so every SKU gets a real price
    for v in CARS:
        k = key(v)
        for cat in CATEGORIES:
            for o in napa_offers_by_car.get((k, cat["label"])) or []:
                if o.pid:
                    cells.append((v, k, cat["label"], o))

    captured = {}                                   # (k, clabel) -> count of offers priced
    pending = list(cells)
    print(f"\n[napa pdp] {len(pending)} offers to price · batch={NAPA_BATCH} "
          f"cooldown={NAPA_COOLDOWN:.0f}s rounds={NAPA_ROUNDS}", flush=True)
    for rnd in range(NAPA_ROUNDS):
        if not pending:
            break
        still = []
        for bi in range(0, len(pending), NAPA_BATCH):
            batch = pending[bi:bi + NAPA_BATCH]
            with Browser(profile="napa", headless=HEADLESS) as b:
                for (v, k, clabel, o) in batch:
                    price, _ = safe(lambda o=o: napa.price(b, o.pid))
                    if price is not None:
                        o.price = price
                        captured[(k, clabel)] = captured.get((k, clabel), 0) + 1
                        raw.write("napa", "offer", store.offer_record(o, v))  # append priced update
                        print(f"    [napa] {k:<22} {clabel:<13} {o.part_number:<12} ${price}", flush=True)
                    else:
                        still.append((v, k, clabel, o))
                        print(f"    [napa] {k:<22} {clabel:<13} {o.part_number:<12} blocked", flush=True)
                    time.sleep(random.uniform(1.0, 2.0))
            if bi + NAPA_BATCH < len(pending):
                print(f"    … cooldown {NAPA_COOLDOWN:.0f}s "
                      f"({sum(captured.values())}/{len(cells)} priced so far)", flush=True)
                time.sleep(NAPA_COOLDOWN + random.uniform(0, 20))
        print(f"  [napa pdp] round {rnd + 1}: {sum(captured.values())}/{len(cells)} priced", flush=True)
        pending = still
        if pending and rnd < NAPA_ROUNDS - 1:
            print(f"    … cooldown {NAPA_COOLDOWN:.0f}s before round {rnd + 2} ({len(pending)} left)", flush=True)
            time.sleep(NAPA_COOLDOWN)

    for v in CARS:
        k = key(v)
        for cat in CATEGORIES:
            offs = napa_offers_by_car.get((k, cat["label"])) or []
            results[k]["categories"][cat["label"]].setdefault("napa", {})["pdp_price"] = {
                "offers": len(offs), "priced": captured.get((k, cat["label"]), 0)}


if RUN_NAPA_PDP:
    _, nerr = safe(_napa_prices)
    if nerr:
        for v in CARS:
            for cat in CATEGORIES:
                results[key(v)]["categories"][cat["label"]].setdefault("napa", {})["pdp_price"] = {"error": nerr}


raw.close()
json.dump(results, open("sweep_results.json", "w"), indent=1)

print("=== SWEEP SUMMARY ===  (sources: %s)" % SOURCES)
for v in CARS:
    k = key(v)
    r = results[k]
    print(f"\n{k}   base={r.get('base_vehicle')} app_id={r.get('application_id')} ops={r.get('operations')}")
    for cat in CATEGORIES:
        c = r["categories"].get(cat["label"], {})
        rp = c.get("repairpal", {})
        na = c.get("napa", {})
        az = c.get("autozone", {})
        pdp = (na.get("pdp_price") or {}).get("priced")
        print(f"  {cat['label']:<14} RP[{rp.get('estimate_variants', rp.get('error', 0))} est]"
              f"  NAPA[{na.get('offers', na.get('error', 0))} off, {pdp} priced]"
              f"  AZ[{az.get('offers', az.get('error', '—'))} off, {az.get('priced', 0)} priced]")

print("\n=== RAW ZONE WRITTEN ===")
for (src, kind), n in sorted(raw.counts.items()):
    print(f"  source={src} {kind}: {n} records")
print("-> data/raw/  (run `python load.py` to build data/curated/inventory.db)")
print("-> sweep_results.json")
