# Storage — the toy that mirrors production

The local layout is shaped exactly like the future S3 → DB pipeline, so going to
production is a backend swap, not a redesign: `file://` → `s3://`, SQLite → Postgres.

```
scraper → data/raw/  → load.py → data/curated/inventory.db → inventory-browser API
          (S3 raw)     (Glue/      (Postgres warehouse)        (unchanged)
                        Lambda)
```

## The three zones

| Zone | Local (toy) | Production | Rule |
| --- | --- | --- | --- |
| **Raw** | `data/raw/source=<src>/dt=<date>/<kind>-<runid>.jsonl` | `s3://…/raw/…` (JSONL→Parquet) | immutable, append-only, **source-pure** |
| **Images** | `data/images/<source>/<asset>.<ext>` | `s3://…/images/…` | sidecar objects, content-addressed |
| **Curated** | `data/curated/inventory.db` (SQLite) | Postgres | the **merged** read model the API serves |

A local directory prefix maps 1:1 to an S3 prefix. The `dt=` partition is the
standard warehouse partition — a prod loader does incremental `dt=` loads.

## Design rules (why it's shaped this way)

- **One record per line (JSONL), batched — not one-file-per-document, not a merged
  blob.** Per-file-per-doc = millions of tiny S3 objects (slow LISTs, throttled
  GETs, $$). A merged blob kills append + provenance. JSONL gives per-document
  granularity with batch-object efficiency. Parquet is the drop-in prod upgrade
  (columnar, cheap warehouse scans) at the same partition layout.
- **Raw is source-pure and append-only.** Each line is a self-describing envelope
  (`source`, `kind`, `scraped_at`, + the record) so the loader needs no external
  context and is fully idempotent. You can replay, audit provenance, and re-derive
  the curated DB at any time.
- **Merge happens in the loader, never in storage.** `load.py` reads all raw,
  dedupes by natural key (**latest `scraped_at` wins**), joins the sources, and
  rebuilds the curated DB (drop + recreate = idempotent).
- **Images are sidecar objects, never inline bytes in JSONL.** The row carries an
  `image_key`; bytes live in the object store, content-addressed by asset id (so a
  re-scrape is a no-op fetch). The loader **inlines** them as SQLite BLOBs for the
  self-contained toy app; in prod the same loader writes the S3 URL into a Postgres
  column instead.

## Natural keys (idempotency)

| Record | Natural key |
| --- | --- |
| `offer` | `(source, base_vehicle, part_number)` — `base_vehicle=0` generic, `>0` fitment |
| `estimate` | `(base_vehicle, operation_id, position)` |
| `vehicle` | `base_vehicle` (RepairPal EMU id — the spine) |

## Curated schema (`data/curated/inventory.db`)

Scraper-owned, normalized:

- `vehicles(base_vehicle PK, year, make, model)` — the spine.
- `estimates(…, base_vehicle FK, operation, category, position, labor_low/high,
  total_low/high, zip)` + `estimate_parts(estimate_id FK, part_name, quantity,
  price_low/high)` — the RepairPal estimate layer.
- `offers(source, base_vehicle, part_name, part_number, brand, title, price,
  list_price, url, fitment, image_key, image BLOB, scraped_at)`,
  `UNIQUE(source, base_vehicle, part_number)` — the retailer catalog layer.
  `price` = displayed price (NAPA PDP actualPrice / AZ retailPrice); `list_price`
  = wholesale/strike (NAPA genpt sale_price / AZ totalPrice).
- View `v_part_price_compare` — flat (part, source, vehicle) cross-source surface.

## Run it

```bash
python sweep.py            # scrape -> raw zone (+ images) + sweep_results.json
python load.py             # raw zone -> curated/inventory.db (the S3->DB step)
```

`SCRAPER_DATA=/path` overrides the data root (point it at a mounted bucket later).
