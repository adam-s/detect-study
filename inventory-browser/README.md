# Inventory Browser

A single-page app to browse the parts datastore — every `(vehicle, part)` with its
**RepairPal estimate** next to the best **NAPA** and **AutoZone** offer (vehicle-specific
fitment preferred over the generic keyword match), filterable by make / model / year /
category / source, full-text searchable, with a slide-out detail panel (every offer +
specs + features + image, next to the RepairPal estimate lines).

```text
React SPA (Vite, :5182)  ──/api──►  FastAPI (:8011, read-only)  ──►  napa.db
        ▲                                  ▲                          (complete dataset)
        └──────────  zod ⇄ Pydantic contract (api/app/schemas.py)  ───┘
```

## Data — the complete reference datastore

It reads **`napa.db`** (bundled at `api/data/napa.db`): the finished
NAPA / RepairPal / AutoZone dataset — **165 vehicles, 8.7k parts, ~2.3k offers, 100%
priced** — built by the reference scraper. The browser, backend, and contract are ported
from the reference inventory-browser so the proven UI maps onto our Python stack 1:1.

Point at a different copy with `NAPA_DB=/path/to/napa.db` (e.g. the live source at
`../../detect-mech-issues/napa/napa.db`). It's opened **read-only** (`mode=ro`).

> A `—` in a NAPA/AutoZone cell means *no matched retailer offer for that RepairPal part*
> (NAPA is matched on ~2.4k rows, AutoZone on ~210) — never a price we failed to capture.
> Every offer that exists carries a real displayed price.

## Layout

```text
inventory-browser/
  api/   FastAPI + SQLAlchemy Core over napa.db, opened mode=ro
    app/db.py        read-only engine (sqlite … ?mode=ro)
    app/schemas.py   Pydantic contract (ported from the reference zod schemas)
    app/queries.py   the inventory SQL (CTE + best-offer subqueries, context-aware facets)
    app/main.py      the four routes
    data/napa.db     the bundled datastore (gitignored)
    tests/           contract + SQL tests over the real DB
  web/   Vite + React + TS — Tailwind v4 (waypoint tokens) + shadcn-style ui/
    src/lib/api.ts          zod-validated client mirroring the Pydantic contract
    src/lib/utils.ts        money/range, spec/feature/taxonomy parsing, offer-url
    src/hooks/useQueryParams.ts   URL query string IS the state
    src/components/ui/       shadcn primitives (sheet, select, table, badge, …)
    src/components/         Filters · PartsTable · PartDetail
    scripts/snapshot.py     Camoufox visual receipts -> .snapshots/
```

## Run

```bash
# API (port 8011) — reads api/data/napa.db
cd api && uv venv && uv pip install -e . fastapi "uvicorn[standard]" sqlalchemy
NAPA_DB="$PWD/data/napa.db" .venv/bin/python -m uvicorn app.main:app --port 8011

# web (port 5182, proxies /api -> :8011)
cd ../web && npm install && npm run dev      # open http://localhost:5182
```

`cd api && NAPA_DB="$PWD/data/napa.db" .venv/bin/python -m pytest` runs the API tests.

## API (`api/app/main.py`)

| Endpoint | Returns |
| --- | --- |
| `GET /api/parts` | filtered/searched/paginated inventory rows. Params: `make, model, year, category, source(napa\|autozone), q, sort(vehicle\|part\|rp_low\|rp_high\|napa\|az), page, limit` |
| `GET /api/facets` | **context-aware** makes / years / categories / models / sources — each lists only values that still return rows given the other active filters |
| `GET /api/part?base_vehicle=&part_name=` | full detail: the RepairPal estimate lines + every offer (all sources) + fit-vehicle count |
| `GET /api/offer-image?part_name=&source=&base_vehicle=` | the resized product image (BLOB) for one offer |

## Frontend

- **Design.** Tailwind v4 with the waypoint design-system tokens (Linear-indigo accent),
  shadcn-style components (`components/ui`), lucide icons, loading skeletons, a radix Sheet.
  TanStack Query for fetch/cache.
- **Single page.** Filter bar → sortable table → row opens a right-side detail Sheet
  (offers with image/specs/features, RepairPal estimate, fit count).
- **URL is the state.** Filters/search/sort/page live in the query string — shareable,
  bookmarkable, back/forward works.
- **Runtime-validated.** `lib/api.ts` parses every response with zod schemas mirroring the
  Pydantic contract, so a backend shape change fails loudly.

## Visual checks

```bash
cd web && ../../scraper/.venv/bin/python scripts/snapshot.py   # needs api+web running
```
