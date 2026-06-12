# Data Contract — The Spine of the Whole Build

> **The rule:** every table and every API is derived from *what data flows into the
> Detect Auto extension*. We are not inventing a schema — we are reconstructing the one
> the real extension already expects, from the
> [Reverse-Engineering Report §7](vscode://file/Users/adamsohn/Projects/detectauto/chrome-extension/docs/REVERSE-ENGINEERING-REPORT.md).
> The fake third-party site *exposes* this data, the content script *scrapes* it, the
> FastAPI backend *stores & serves* it, and the agent *reasons over* it.

This doc is the single source of truth for Phase modeling. When in doubt about a field,
it comes from here.

---

## 1. Where the data comes from (the three faces of the same data)

```
 ┌─────────────────────┐   scrape DOM    ┌──────────────────┐   POST sync   ┌──────────────┐
 │ FAKE "Tekmetric"    │ ───────────────▶│ Chrome extension │──────────────▶│  FastAPI +   │
 │ site (React)        │                 │ content script + │               │  Postgres    │
 │  shows a RO +       │◀─────────────── │ side-panel chat  │◀──────────────│  (our build) │
 │  inspection         │   (tech reads)  └──────────────────┘   GET data    └──────────────┘
 └─────────────────────┘                                                           ▲
        the SAME vehicle/RO/inspection rows live in Postgres ───────────────────────┘
```

The extension's real job (report §1): *read the RO/inspection a tech is looking at, sync
it to the backend, and use an LLM to draft concerns, maintenance recs, and pricing.* Our
toy reproduces exactly that loop with fake data.

---

## 2. The entities (Postgres tables)

Derived from the recovered endpoint groups (report §7) and the inspection severity
vocabulary (report §8). Names are ours; the *shape* mirrors theirs.

| Table | Mirrors (their surface) | Key fields |
|---|---|---|
| `shop` | `tenants/*`, multi-tenant by subdomain | `id`, `name`, `url_identifier`, `platform` (`tekmetric`\|`shopware`) |
| `vehicle` | `vehicles/*`, `sync-vehicle` | `id`, `shop_id`, `vin`, `year`, `make`, `model`, `engine`, `mileage`, `plate` |
| `repair_order` | `repair-orders/*`, `ro-metadata` | `id`, `shop_id`, `vehicle_id`, `ro_number`, `status`, `customer_concern`, `odometer`, `created_at` |
| `inspection` | `inspections/*`, `inspection-results` | `id`, `repair_order_id`, `vehicle_id`, `status`, `created_at` |
| `inspection_group` | `inspections/groups` | `id`, `inspection_id`, `name` (e.g. "Brakes", "Tires", "Fluids") |
| `inspection_item` | `inspections/tasks`, `inspection-results` | `id`, `group_id`, `name`, `severity`, `note`, `measurement` |
| `job_category` | `job-categories/sync` | `id`, `shop_id`, `name` (e.g. "Brake Service") |
| `maintenance_interval` | `intervals/by-tenant`, `MaintenanceIntervalMapping` | `id`, `shop_id`, `job_category_id`, `name`, `mileage_interval`, `months_interval` |
| `maintenance_record` | history behind `vehicle-maintenance-states` | `id`, `vehicle_id`, `performed_at`, `mileage`, `job_category_id`, `description` |
| `competitor_price` | `competitor-pricing/calculate` | `id`, `shop_id`, `job_category_id`, `price`, `source` |
| `sound_clip` | (our addition — the upload) | `id`, `repair_order_id`, `filename`, `uploaded_at` |
| `diagnosis` | output of `sound-diagnostics/app/predict.py` | `id`, `sound_clip_id`, `fault_probability`, `verdict`, `engine_knock_probability`, `top_causes` (JSONB) |
| `chat_session` | `chat`, `chat/completions` | `id`, `repair_order_id`, `state` (JSONB workflow state) |
| `chat_turn` | (our addition — agent turns) | `id`, `session_id`, `role`, `content`, `choices` (JSONB), `selected` |

### The severity enum (canonical — report §8, the DVI green/yellow/red model)
```
severity: Literal["green", "yellow", "red"]
#  green  = CHCKD       checked / OK
#  yellow = MAYRQRATTN  may require attention
#  red    = RQRSATTN    requires attention   ← the agent's "RED_QUESTIONS" focus
```
This is the single most important enum in the project — it drives which inspection items
the agent asks follow-up questions about.

### Relationships (the ones you'll model with `relationship()`)
```
shop 1──N vehicle 1──N repair_order 1──1 inspection 1──N inspection_group 1──N inspection_item
shop 1──N job_category 1──N maintenance_interval
vehicle 1──N maintenance_record
repair_order 1──N sound_clip 1──1 diagnosis
repair_order 1──N chat_session 1──N chat_turn
```

---

## 3. The API surface (FastAPI routes we mirror)

A focused subset of the ~60 endpoints (report §7) — only what the demo loop touches.

| Method + path | Mirrors | Returns / does |
|---|---|---|
| `GET /vehicles/{id}` | `vehicles/by-...` | vehicle + current mileage |
| `GET /repair-orders/{id}` | `ro-metadata` | RO + vehicle + nested inspection |
| `POST /repair-orders/{id}/sync` | `sync-for-maintenance` | content script pushes scraped RO → upsert |
| `GET /vehicles/{id}/maintenance-state` | `utils/vehicle-maintenance-states` | what's **due** (intervals vs mileage vs history) |
| `GET /vehicles/{id}/recommendations` | `utils/vehicle-recommendations` | recommended jobs + severity |
| `POST /sound/upload` | (our addition, AWS side-channel §6.11) | accept wav → run `predict.py` → store `diagnosis` |
| `GET /pricing/{job_category_id}` | `competitor-pricing/calculate` | a price for a job |
| `POST /chat/{session_id}/turn` | `chat`, `chat/completions` | **the agent** — SSE stream of the next MC turn |

> **Backend-proxy pattern (report §6.8):** the LLM key never touches the client. The
> extension calls `POST /chat/.../turn`; FastAPI + Pydantic AI fan out to the model. Same
> shape as their `/api/v1/chat*` proxy.

---

## 4. The 5 seed cars (the fixture)

Five vehicles, each with a maintenance history and a "currently-open" RO + inspection,
designed so each one exercises a *different* agent path. These are also the sound bites
you'll pick from `sound-diagnostics`.

| # | Vehicle | Open complaint | Inspection reds | Sound bite → expected fault |
|---|---|---|---|---|
| 1 | 2016 Honda Civic, 98k mi | "grinding when braking" | brakes (red), front pads 2mm | brake grind → `brakes` |
| 2 | 2014 Ford F-150, 142k mi | "squeal on cold start" | belt (yellow) | belt squeal → `belt` |
| 3 | 2018 Toyota Camry, 71k mi | "knocking under accel" | none yet | engine knock → `low_oil`/knock |
| 4 | 2015 Subaru Outback, 120k mi | "whine when turning" | PS fluid low (yellow) | whine → `power_steering` |
| 5 | 2017 VW Jetta, 88k mi | "tick at idle" | oil change overdue (red) | tick → `low_oil` |

Each maps a **sound** (→ `predict.py` fault) × **inspection severity** × **maintenance
history gap** → the agent's job is to fuse all three into a recommendation.

---

## 5. How the agent uses this data (the "architect from scratch" story)

The interviewer wants AI *re-architected*. The thesis encoded in this contract:

> **Don't let the LLM free-associate. Give it grounded structured inputs and make it run a
> bounded decision workflow with typed, multiple-choice turns.**

The Pydantic AI agent receives three grounded inputs for an RO:
1. **Sound diagnosis** — `diagnosis.top_causes` from `predict.py` (audio → fault, honest top-k).
2. **Inspection findings** — `inspection_item`s, especially `severity == "red"`.
3. **Maintenance gap** — `maintenance-state` (intervals vs history vs mileage).

It then emits **structured turns** (`chat_turn.choices`) — the tech answers by clicking,
not typing (it's a demo, and it mirrors `RED_QUESTIONS`). After N turns it converges to a
typed `Recommendation` output (Pydantic-validated), with pricing attached. That typed,
grounded, bounded-workflow design *is* the pitch.

---

*Next: [00-MASTER-PLAN.md](00-MASTER-PLAN.md) sequences this into vertical-slice phases
with the skills to recall at each step.*
