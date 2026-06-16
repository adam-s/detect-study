# 03 — Scraper data model: what's available, what we need, how we store it

A design study for the `scraper/` package. Decides the **curated schema** the raw
zone folds into, and how that data feeds the app. Written after a field-level audit
of all three sources, the app's consumption side, and the current storage.

> **The one-sentence problem.** Today every scraped row is keyed by
> `base_vehicle` — and the sweep passes *RepairPal's* `base_vehicle` id for **all**
> sources. So a NAPA brake pad that fits ten cars is stored ten times, each tagged
> with a RepairPal id that means nothing to NAPA, and cars RepairPal doesn't cover
> (the Outback) become ghost vehicles with a null make/model. The fix is to stop
> treating "an offer" as one thing: it is really **three** — a part, a price, and a
> fitment — and only the fitment is per-vehicle.

---

## 1. What data is AVAILABLE

Three sources, three shapes. The key asymmetry: **RepairPal describes a *job*
generically; NAPA and AutoZone describe a *SKU* concretely.**

### RepairPal (open HTTP) — the estimate spine
- **Vehicle id:** `base_vehicle` (int), resolved from year+make+model.
- **Per vehicle:** ~180 `operations` `{id, name, category}` (Brakes, Engine, …).
- **Per operation:** labor range + total range, and **generic parts** —
  `{part (canonical name, NOT a SKU), position, quantity, total_price{low,high}}`,
  split into position variants ("Front", "Front and Rear, All").
- **No images. No SKU. No brand.** Prices are estimate *ranges*, not a sold price.
- Available-but-unused: dealer-vs-independent split, labor notes, footnotes.

### NAPA (genpt HTTP + PDP browser) — fitment-confirmed SKUs
- **Vehicle id:** `application_id` e.g. `"1_32_6_2016"` (`vehicleType_make_model_year`).
- **Per SKU:** `pid`, `part_number`, `brand`, `title`, `product_line`, `part_type`
  taxonomy (`"Brake Pads|348270304"`), `engine[]`/`sub_model[]` fitment,
  `primary_image` (Scene7 asset). PDP URL is deterministic from `pid`.
- **Pricing (the trap):** genpt `sale_price` = **wholesale** (~25–40 % low);
  the **real displayed price is the PDP `actualPrice`** (Cloudflare-gated, browser).
- Search only matches curated phrases ("disc brake pad" ✓, "brake pad" ✗) — the
  crosswalk in `detect-mech-issues/napa/data/crosswalk.json` has the working terms.

### AutoZone (VCFG + shelf + DataDome price, browser) — fitment-confirmed SKUs
- **Vehicle id:** `{makeId, modelId, vehicleTypeId}` (+ engine/submodel optional).
- **Per SKU (shelf):** `itemId`, `partNumber`, `brandName`, `itemDescription` (short
  title only), `partGroupId`/`partGroupName` taxonomy, `location` (Front/Rear),
  `vehicleFitment` (`EXACT`/`NEEDS_MORE_INFO`), `warranty`, `availability`,
  `productImageUrl`, URL.
- **Per SKU (PDP `productDetailsAces.product`):** `featuresAndBenefits` (the marketing
  bullets), `productAttributes` (specs), `warranty` — the **rich description** the
  shelf omits. (Verified live on `/p/duralast-radiator-a13460/598792`.)
- **Pricing:** shelf has **no price**; a DataDome-gated call gives `retailPrice`
  (**real displayed**), `totalPrice` (with core), `corePrice`. The endpoint accepts
  **comma-separated itemIds**, so one call prices a whole category's offers at once.

### The pricing truth table (verified against live data)

| Source | "list" / wholesale | **real displayed** | how to get the real one |
|---|---|---|---|
| RepairPal | — | part *range* `total_price{low,high}` | in the estimate JSON |
| NAPA | genpt `sale_price` | **`actualPrice`** (PDP) | browser, Cloudflare |
| AutoZone | `totalPrice` (w/ core) | **`retailPrice`** | browser, DataDome |

**Price is a per-SKU attribute, not per-vehicle** — confirmed: the same NAPA/AZ SKU
returns the same price for every car it fits. This is the linchpin of the redesign.

---

## 2. What data we NEED (the app's consumption side)

The app already separates **mutable state** (its DB: repair orders, inspections,
diagnoses, chat) from **static reference data** (JSON under `backend/app/data/napa/`).
**Scraped data is reference data** — it feeds the estimate layer, not the app's
relational tables.

The consumer is `estimates.py :: estimate_for(ro_number)`, which today reads
`priority_ros.json` + `parts_index.json` and returns one shape:

```
Estimate {
  operation, labor_low, labor_high, total_low, total_high,
  parts: [ EstimatePart {
    part,            # GENERIC name, e.g. "Disc Brake Rotor"  (from RepairPal)
    position, quantity, price_low, price_high,   #          (from RepairPal)
    brand, napa_title, pid, image                # ENRICHMENT (from NAPA)
  } ]
}
```

So the app needs, **per vehicle + operation**: the RepairPal estimate *structure*
(labor/total + generic parts with qty/position/range), with each generic part
**enriched** by a real SKU's brand/title/price/image. That enrichment link — generic
RepairPal part name → concrete NAPA/AZ SKU — is exactly what `parts_index.json` is,
and what we must store as a first-class **crosswalk**.

**Vehicle key in the app:** `vehicle.vin` (unique) + `(year, make, model)`. The
scraper only knows YMM (it resolves YMM → each source's native id), so **YMM is the
canonical join key**; VIN is attached from the app/seed; the RO→vehicle map lives in
the app.

---

## 3. The model: an offer is THREE things

| Concept | Granularity | Per-vehicle? | Today |
|---|---|---|---|
| **Part** (SKU identity + price + image) | one per SKU | **no** | duplicated per car |
| **Fitment** (this SKU fits this car) | SKU × vehicle | **yes** | merged into the part row |
| **Estimate** (RepairPal labor + generic parts) | vehicle × operation | yes | separate (ok) |
| **Vehicle** (canonical car + every source's id) | one per car | — | only RepairPal id kept |
| **Crosswalk** (RepairPal generic part → real SKU) | per part name | no | only in `parts_index.json` |

Splitting Part from Fitment removes the duplication **and** the namespace bug: the
SKU is stored once with its own source id; the per-car relationship lives in
`fitment`; the vehicle row carries *all three* source ids so nothing is orphaned.

---

## 4. Proposed curated schema (SQLite — `scraper/data/curated/inventory.db`)

```sql
-- One row per real car. Every source's native id is an attribute here, so any
-- source can be (re)scraped without losing identity. YMM is the join key to the app.
CREATE TABLE vehicle (
  vehicle_id              INTEGER PRIMARY KEY,
  year INTEGER, make TEXT, model TEXT,
  vin                     TEXT,            -- when known (from the app/seed)
  repairpal_base_vehicle  INTEGER,
  napa_application_id      TEXT,
  autozone_make_id INTEGER, autozone_model_id INTEGER, autozone_vehicle_type_id INTEGER,
  UNIQUE(year, make, model)
);

-- One row per SKU per source: VEHICLE-INDEPENDENT identity + price + image.
CREATE TABLE part (
  source       TEXT,          -- napa | autozone
  part_number  TEXT,
  pid          TEXT,          -- NAPA pid / AZ itemId
  brand        TEXT,
  title        TEXT,          -- short title / itemDescription
  description  TEXT,          -- marketing copy + feature bullets (NAPA features /
                              --   AZ featuresAndBenefits) — from the PDP, not the shelf
  attributes   TEXT,          -- JSON specs (NAPA specification_attributes / AZ productAttributes)
  category     TEXT,          -- our system label: Brakes, Engine, A/C, ...
  taxonomy     TEXT,          -- source taxonomy (NAPA part_type / AZ partGroup)
  price        REAL,          -- REAL displayed (NAPA actualPrice / AZ retailPrice)
  list_price   REAL,          -- wholesale (NAPA sale_price) / AZ totalPrice
  core_price   REAL,          -- AZ core charge (nullable)
  warranty     TEXT,          -- AZ warranty (nullable)
  url          TEXT,
  image_key    TEXT,
  scraped_at   TEXT,
  PRIMARY KEY (source, part_number)
);

-- MANY-TO-MANY: which vehicles a SKU fits, under what search/category. No price here.
CREATE TABLE fitment (
  vehicle_id    INTEGER REFERENCES vehicle(vehicle_id),
  source        TEXT,
  part_number   TEXT,
  part_query    TEXT,         -- the query/category it surfaced under
  fitment_level TEXT,         -- EXACT | NEEDS_MORE_INFO | UNIVERSAL
  position      TEXT,         -- Front | Rear | All (nullable)
  PRIMARY KEY (vehicle_id, source, part_number, part_query),
  FOREIGN KEY (source, part_number) REFERENCES part(source, part_number)
);

-- RepairPal estimate spine (generic parts, not SKUs).
CREATE TABLE estimate (
  estimate_id  INTEGER PRIMARY KEY,
  vehicle_id   INTEGER REFERENCES vehicle(vehicle_id),
  operation_id INTEGER, operation TEXT, category TEXT, position TEXT,
  labor_low REAL, labor_high REAL, total_low REAL, total_high REAL, zip TEXT,
  UNIQUE(vehicle_id, operation_id, position)
);
CREATE TABLE estimate_part (
  estimate_part_id INTEGER PRIMARY KEY,
  estimate_id  INTEGER REFERENCES estimate(estimate_id),
  part_name    TEXT,          -- GENERIC RepairPal name
  position     TEXT, quantity INTEGER, price_low REAL, price_high REAL
);

-- BRIDGE: RepairPal generic part name -> best-match real SKU per source.
CREATE TABLE part_crosswalk (
  repairpal_part TEXT,
  source         TEXT,
  part_number    TEXT,
  query          TEXT,         -- the search phrase used to find it
  PRIMARY KEY (repairpal_part, source),
  FOREIGN KEY (source, part_number) REFERENCES part(source, part_number)
);
```

The app's `estimate_for` becomes a join: `estimate` ⋈ `estimate_part` ⋈
`part_crosswalk` ⋈ `part` — generic structure from RepairPal, real
brand/title/price/image from the matched SKU. No duplication, no namespace bug.

---

## 5. Where & how it lives (the pipeline)

```
 sources ──► RAW ZONE (immutable JSONL, source-pure, append-only)
             data/raw/source=<src>/dt=<date>/<kind>-<runid>.jsonl   + image sidecars
                 │   load.py  (normalize + dedup + inline images)
                 ▼
             CURATED DB (SQLite, the schema above)  ── source of truth
                 │   export step
                 ▼
             APP REFERENCE  (priority_ros.json / parts_index.json, or read DB directly)
                 │
                 ▼
             estimates.py :: estimate_for(ro)  ──►  extension estimate card
```

- **Raw zone unchanged in spirit, fixed in content:** each raw record carries its
  **source-native** vehicle id (napa `application_id` / az ids) plus canonical YMM —
  never RepairPal's `base_vehicle` borrowed across sources.
- **Curated DB** is SQLite (consistent with the rest of the repo after the
  Postgres→SQLite move). Normalized per §4.
- **App handoff:** keep the app decoupled — an export step builds the per-RO
  reference JSON the app already reads (mapping vehicle→RO from the seed). Reading
  the curated DB directly is the alternative; see open decisions.

---

## 6. Sweep fixes this exposes (capture depth, not just shape)

The audit surfaced that the sweep captures a **thin slice** of each SKU. Three fixes,
independent of the schema:

1. **Price EVERY offer, not just the first.** Today only `offs[0]` per (car, category)
   is priced, so 4 of every 5 offers have `price: null` (e.g. AutoZone `A13460`
   radiator — the page shows **$376.99**, we stored null). AutoZone's price endpoint
   takes **comma-separated itemIds** → one call prices the whole category. NAPA needs
   one PDP read per SKU (folds into the long-backoff batching).
2. **Capture the rich description.** Store `featuresAndBenefits` / NAPA `features` +
   `productAttributes` specs, not just the short title. These live on the **PDP**, so
   the price visit and the description capture should happen in the **same** nav.
3. **NAPA: real price + working `list_price`.** `price` = PDP `actualPrice` (not the
   genpt `sale_price`); `list_price` = genpt `sale_price` (the field is currently
   mis-read and always null).

## 7. Migration from today

1. Raw zone: change `offer_record` to take a **canonical vehicle ref + source id**,
   not `base_vehicle`; split identity vs fitment fields; add description/attributes.
2. `load.py`: build `vehicle` (merge the 3 source ids by YMM), `part` (dedup by
   `source, part_number`), `fitment` (the per-car rows), keep `estimate`/`estimate_part`,
   add `part_crosswalk` (seed from the NAPA crosswalk + matched SKUs).
3. Re-run the sweep once into the new schema, with the §6 capture fixes (price all
   offers + PDP description) and the long-backoff NAPA price pass.

---

## 8. Decisions (settled)

1. **Get the RAW data right first.** Priority is complete, correct raw capture
   (full fields, every offer priced, description, YMM-keyed). The curated schema (§4)
   and app handoff are designed but **deferred** — "get the raw data, then decide how
   we work with it." §4/§5 are the target; §6 (capture fixes) is the immediate work.
   *(Status: the raw zone already lands YMM-keyed + wide, so the §4 curated DB is now
   built by `load.py` and read by `inventory-browser/`; the app handoff in §5 — the
   per-RO reference export for `estimates.py` — is still the deferred piece.)*
2. **Capture wide.** Store the rich fields (description/features, attributes/specs,
   warranty, real price on every offer, `engine`/`sub_model` fitment).
3. **Canonical vehicle key: YMM** (year/make/model). The raw record carries YMM +
   each source's native id; never RepairPal's `base_vehicle` borrowed across sources.
4. **Keep ALL matched SKUs** per RepairPal generic part (brand choice + price compare).

## 9. Immediate work — raw capture rework

Per the decisions, the next implementation targets the RAW zone only:

1. **Re-key raw records by YMM + source-native id** (drop borrowed `base_vehicle`).
2. **Capture wide** — extend `Offer`/`offer_record` and each source to pull
   description/features, attributes, `pid`, fitment level/position, core price.
   NAPA: add `description`/`features` to `FIT_FL`. AutoZone: pull
   `featuresAndBenefits`/`productAttributes` from the PDP `productDetailsAces`.
3. **Price every offer** (AZ batch itemIds; NAPA per-PDP in the long-backoff pass)
   and fix NAPA price routing (`actualPrice`→price, `sale_price`→list_price).
4. Re-run the sweep into the enriched raw zone; curated/load.py comes later.
```
