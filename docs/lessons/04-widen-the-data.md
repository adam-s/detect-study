# Lesson 04 — Widen the data: 5 cars, maintenance history, what's due (Phase 4)

> Phase 1–3 walked **one** car end-to-end. Now we widen the spine. We add the **maintenance
> side of the data** (intervals + per-car service history), compute **what's due / overdue**
> as a *pure function*, expose it as two endpoints, and give the fake site a **car switcher**
> backed by **TanStack Query**. After this, each of the five cars drives its own path — its
> own RO, its own sound bite, its own recommendations.
>
> ```
> job_category ─1─N─ maintenance_interval        ┐
>                                                 ├─▶ compute_due(intervals, records, mileage)
> vehicle ─1─N─ maintenance_record ───────────────┘        │  pure, no DB
>                                                           ▼
>   GET /vehicles/{id}/maintenance-state   ── what's overdue
>   GET /vehicles/{id}/recommendations     ── overdue maint. ＋ red inspection items, fused
>                                                           │
>                                          ⚛️ fake site: switcher + useQuery render it
> ```
>
> **HOW TO USE THIS LESSON.** Every block is **spelled out in full** — type it (or paste it when
> you're racing the clock), read the *why*, and run each `✓ CHECKPOINT` to prove it works before
> moving on. Run from the repo root unless told otherwise.
>
> **The interview thread this serves:** the agent's third grounded input (after sound + red
> inspection items) is the **maintenance gap** — "this car is 8,000 mi past its brake-fluid
> interval." Phase 4 *builds and serves* that gap; Phase 5 *feeds it to the agent*. Keeping the
> due/overdue logic a **pure function** is the point: it's the kind of "reshape this data
> structure" problem interviewers hand you, and it stays unit-testable with no database in sight.

---

## Substep 1 — The maintenance models (extend `models.py`)

**Why:** the existing [models.py](../../backend/app/models.py) stops at `Diagnosis`. The agent's
"maintenance gap" needs three more tables, straight from
[01-DATA-CONTRACT.md §2](../plan/01-DATA-CONTRACT.md):

| New table | Holds | The N-side of… |
| --- | --- | --- |
| `job_category` | a service *kind* — "Brake Service", "Oil Change" | — |
| `maintenance_interval` | how often a category is due (every N miles) | `job_category` |
| `maintenance_record` | a job actually performed on a car, at a mileage | `vehicle` **and** `job_category` |

> **A contract simplification, named out loud.** The contract hangs intervals off a `shop`
> (multi-tenant). This repo has **no `shop` table** — we collapsed it for the demo. So intervals
> are *global* (the one shop's intervals), attached straight to `job_category`. Say this in the
> interview: "*I modeled the shape, then dropped the multi-tenant dimension that the 48-hour
> demo doesn't exercise.*" Knowing what you cut is as much the signal as what you kept.

The first new class is **spelled out** — it's the template for the other two. Add to the bottom
of `models.py` (and note the two new imports up top):

```python
# add to the existing import line — Date for a calendar column, the rest you already import:
from datetime import date
from sqlalchemy import Date, ForeignKey, JSON, String


class JobCategory(Base):
    __tablename__ = "job_category"
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str]                                 # "Brake Service", "Oil Change", …
    intervals: Mapped[list["MaintenanceInterval"]] = relationship(back_populates="job_category")
    records: Mapped[list["MaintenanceRecord"]] = relationship(back_populates="job_category")
```

The other two have the same shape as the classes you wrote in Phase 1
([RepairOrder](../../backend/app/models.py) at lines 17–25) — a PK, some columns, FK + the
matching `relationship(back_populates=...)`:

```python
class MaintenanceInterval(Base):
    __tablename__ = "maintenance_interval"
    id: Mapped[int] = mapped_column(primary_key=True)
    job_category_id: Mapped[int] = mapped_column(ForeignKey("job_category.id"))
    mileage_interval: Mapped[int]                                    # due every N miles, e.g. 30_000
    months_interval: Mapped[int | None] = mapped_column(default=None)
    job_category: Mapped["JobCategory"] = relationship(back_populates="intervals")


class MaintenanceRecord(Base):
    __tablename__ = "maintenance_record"
    id: Mapped[int] = mapped_column(primary_key=True)
    vehicle_id: Mapped[int] = mapped_column(ForeignKey("vehicle.id"))
    job_category_id: Mapped[int] = mapped_column(ForeignKey("job_category.id"))
    mileage: Mapped[int]                              # odometer reading WHEN the job was done
    performed_at: Mapped[date] = mapped_column(Date)
    description: Mapped[str] = mapped_column(default="")
    vehicle: Mapped["Vehicle"] = relationship(back_populates="maintenance")
    job_category: Mapped["JobCategory"] = relationship(back_populates="records")
```

Finally, the back-reference on `Vehicle` so a car can see its own history. Add **one line** to
the existing `Vehicle` class (next to its `repair_order` relationship):

```python
    maintenance: Mapped[list["MaintenanceRecord"]] = relationship(back_populates="vehicle")
```

> **Why two FKs on `maintenance_record`.** A service record is the join of *which car* and *what
> kind of job* — "the Civic got a Brake Service at 60k." That's a vehicle FK **and** a
> job-category FK on the same row. It's the table the due-logic groups over in Substep 3.

**✓ CHECKPOINT (models import):** they parse and the registry sees the new tables —
```sh
cd backend && uv run python -c "
from app.models import Base, JobCategory, MaintenanceInterval, MaintenanceRecord
print(sorted(Base.metadata.tables))
" && cd ..
```
prints a list now containing `job_category`, `maintenance_interval`, `maintenance_record`.

> The models exist in Python now, but the **database** doesn't have these tables yet — and this is
> the phase where [seed.py](../../backend/app/seed.py)'s own comment promised "Alembic replaces
> [`create_all`] in Phase 4." That's Substep 1b: we make **migrations** own the schema.

---

## Substep 1b — Alembic owns the schema (migrations replace `create_all`)

**Why:** until now [seed.py:9-11](../../backend/app/seed.py#L9-L11) built the schema with
`drop_all` → `create_all` — fine for one table, wrong the moment a schema has to *change without
losing data*. That's what Alembic is: a **versioned, reviewable history** of schema changes you can
roll forward and back. We're past the throwaway-slice stage, so we bring it in now and never call
`create_all` again. Your interview line: *"`create_all` is for a spike; the moment the schema is
real, migrations own it — each change is a reviewed, reversible script, not a silent `drop_all`."*

Install it and scaffold the **async** template (it must match your asyncpg engine in
[db.py:10](../../backend/app/db.py#L10) — the default sync template would fail to connect):

```sh
cd backend
uv add alembic
uv run alembic init -t async alembic      # creates alembic/ (env.py, versions/) + alembic.ini
```

Three edits wire Alembic to *your* models and *your* database URL — don't duplicate the URL, read
the one `db.py` already owns. In **`backend/alembic/env.py`**:

```python
# 1) near the top, after `config = context.config`, import your metadata + URL and inject the URL:
from app.db import DATABASE_URL        # the SAME asyncpg URL the app uses — one source of truth
from app.models import Base

config.set_main_option("sqlalchemy.url", DATABASE_URL)

# 2) replace the template's `target_metadata = None` with your registry, so --autogenerate
#    can DIFF your models against the live DB:
target_metadata = Base.metadata

# 3) (nice-to-have) in do_run_migrations(...), add compare_type so column-type changes are caught:
#    context.configure(connection=connection, target_metadata=target_metadata, compare_type=True)
```

> Two gotchas the template hides: **(a)** `env.py` has to import `app.models` — that works because
> `alembic init` sets `prepend_sys_path = .` in `alembic.ini`, and you run `alembic` from
> `backend/`, so `app` is importable. **(b)** The async template's `run_async_migrations()` already
> uses `async_engine_from_config` — that's the whole reason we chose `-t async`; it speaks asyncpg,
> a plain `alembic init` would hand you a sync `env.py` that can't open your connection.

Now **baseline the whole schema in one migration.** The DB still has the Phase 1–3 tables from the
old `create_all`; to get a *complete* first migration (so a fresh clone can build the schema from
zero), drop them once, then autogenerate against an empty database:

```sh
# the LAST direct drop_all you'll ever run — it just clears the slate for Alembic to baseline:
uv run python -c "
import asyncio
from app.db import engine
from app.models import Base
async def reset():
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
asyncio.run(reset())
"

uv run alembic revision --autogenerate -m "baseline: vehicles, ROs, inspections, diagnosis, maintenance"
uv run alembic upgrade head            # creates ALL tables from the generated script
cd ..
```

> **Always read the autogenerated script before `upgrade`.** Open the new file under
> `backend/alembic/versions/` — it should `op.create_table(...)` all eight tables (the five from
> Phases 1–3 *plus* `job_category`, `maintenance_interval`, `maintenance_record`). Autogenerate is a
> draft, not an oracle: it misses some changes (server defaults, certain type tweaks) and you edit
> the script when it's wrong. Reading it is the habit the tool exists to enable.

**✓ CHECKPOINT (migration applied):**
```sh
cd backend && uv run alembic current && cd ..
```
prints your revision id as `(head)`. In `psql`, `\dt` lists all eight tables, and
`SELECT version_num FROM alembic_version;` shows that same id — Alembic's bookmark for "where this
DB is." From here, every model change is `alembic revision --autogenerate -m "…"` →
read → `alembic upgrade head`.

---

## Substep 2 — Seed five cars with history (`seed.py`)

**Why:** one Civic can't show "switch cars, get a different path." We seed the
[five fixtures from the contract](../plan/01-DATA-CONTRACT.md) — each a different sound × severity
× maintenance gap — plus the shared interval table they're all measured against.

Your current [seed.py](../../backend/app/seed.py) builds one object graph by *assignment*
(SQLAlchemy wires the FKs; `session.add(root)` cascades). We keep exactly that technique — just
more of it, and lifted into small helpers so five cars don't become 200 lines of copy-paste.

First, the **shared intervals** (the shop's policy — same for every car). Spelled out:

```python
# the catalog of job kinds, and how often each is due (miles)
CATEGORIES = {
    "Oil Change":        5_000,
    "Brake Service":    30_000,
    "Power Steering":   60_000,
    "Serpentine Belt":  70_000,
}


def seed_catalog(session) -> dict[str, JobCategory]:
    cats = {name: JobCategory(name=name) for name in CATEGORIES}        # name -> JobCategory
    for name, miles in CATEGORIES.items():
        cats[name].intervals.append(MaintenanceInterval(mileage_interval=miles))
        session.add(cats[name])
    return cats                                                         # so cars can reference them
```

Read the shape: a dict-comprehension builds the categories, then each gets one interval appended
**through its relationship** — no manual `job_category_id=`, the assignment wires it. Returning the
`name -> JobCategory` map lets the car seeds say `cats["Brake Service"]` instead of juggling ids.

Now **one car fully spelled out** — the Civic, our Phase-1 car — as the template:

```python
def seed_civic(session, cats: dict[str, JobCategory]) -> None:
    civic = Vehicle(vin="1HGCV1F30JA000001", year=2016, make="Honda", model="Civic", mileage=98_000)
    RepairOrder(
        ro_number="RO-1001", vehicle=civic,
        customer_concern="grinding when braking", odometer=98_000,
        inspection=Inspection(items=[
            InspectionItem(group="Brakes", name="Front brake pads", severity="red", note="2mm remaining"),
            InspectionItem(group="Brakes", name="Rotors", severity="yellow", note="light scoring"),
        ]),
    )
    # history: brakes done long ago (→ overdue), oil recent (→ ok)
    civic.maintenance = [
        MaintenanceRecord(job_category=cats["Brake Service"], mileage=60_000, performed_at=date(2021, 5, 1)),
        MaintenanceRecord(job_category=cats["Oil Change"],    mileage=95_000, performed_at=date(2024, 9, 1)),
    ]
    session.add(civic)
```

> Wait — `RepairOrder(... inspection=Inspection(...))` but we never bind it to a variable? That's
> fine: assigning `vehicle=civic` inside the constructor registers it on `civic.repair_order`, so
> `session.add(civic)` still cascades to the RO, its inspection, and the items. Same trick as your
> original seed at [seed.py:24-32](../../backend/app/seed.py#L24-L32), one level deeper.

The other four follow the same skeleton, with data from the
[contract's fixture table](../plan/01-DATA-CONTRACT.md). Each one's history is aimed at the
due/overdue status noted in its comment:

```python
def seed_f150(session, cats):
    truck = Vehicle(vin="1FTFW1EF0EF000002", year=2014, make="Ford", model="F-150", mileage=142_000)
    RepairOrder(ro_number="RO-1002", vehicle=truck,
        customer_concern="squeal on cold start", odometer=142_000,
        inspection=Inspection(items=[
            InspectionItem(group="Belts", name="Serpentine belt", severity="yellow", note="glazed"),
        ]),
    )
    # belt last done at 65k, interval 70k → due at 135k, now 142k → overdue by 7k
    truck.maintenance = [MaintenanceRecord(job_category=cats["Serpentine Belt"], mileage=65_000, performed_at=date(2019, 3, 1))]
    session.add(truck)


def seed_camry(session, cats):
    camry = Vehicle(vin="4T1BF1FK0JU000003", year=2018, make="Toyota", model="Camry", mileage=71_000)
    RepairOrder(ro_number="RO-1003", vehicle=camry,
        customer_concern="knocking under accel", odometer=71_000,
        inspection=Inspection(items=[]),                               # no reds yet — sound carries this one
    )
    # oil change overdue: last at 64k, interval 5k → due by 69k, now 71k
    camry.maintenance = [MaintenanceRecord(job_category=cats["Oil Change"], mileage=64_000, performed_at=date(2024, 1, 1))]
    session.add(camry)


def seed_outback(session, cats):
    car = Vehicle(vin="4S4BSANC0F0000004", year=2015, make="Subaru", model="Outback", mileage=120_000)
    RepairOrder(ro_number="RO-1004", vehicle=car,
        customer_concern="whine when turning", odometer=120_000,
        inspection=Inspection(items=[
            InspectionItem(group="Fluids", name="Power steering fluid", severity="yellow", note="low"),
        ]),
    )
    car.maintenance = [MaintenanceRecord(job_category=cats["Power Steering"], mileage=55_000, performed_at=date(2019, 6, 1))]
    session.add(car)


def seed_jetta(session, cats):
    jetta = Vehicle(vin="3VWLA7AJ0HM000005", year=2017, make="VW", model="Jetta", mileage=88_000)
    RepairOrder(ro_number="RO-1005", vehicle=jetta,
        customer_concern="tick at idle", odometer=88_000,
        inspection=Inspection(items=[
            InspectionItem(group="Fluids", name="Engine oil", severity="red", note="overdue, low"),
        ]),
    )
    # oil badly overdue: last at 70k, interval 5k → due 75k, now 88k
    jetta.maintenance = [MaintenanceRecord(job_category=cats["Oil Change"], mileage=70_000, performed_at=date(2023, 2, 1))]
    session.add(jetta)
```

Finally, rewrite `main()` to call them in order — the catalog first (the cars reference it). **The
schema is Alembic's job now**, so `main()` no longer builds tables; it only owns **data**. To stay
re-runnable, it *wipes* the rows first and re-inserts:

```python
async def main() -> None:
    async with SessionLocal() as session:
        # schema belongs to Alembic now — we only manage DATA. TRUNCATE ... RESTART IDENTITY
        # wipes every table AND resets the id sequences to 1, so reseeds are deterministic
        # (ids stay 1..5); CASCADE means we don't have to order them by FK.
        tables = ", ".join(t.name for t in Base.metadata.sorted_tables)
        await session.execute(text(f"TRUNCATE {tables} RESTART IDENTITY CASCADE"))
        cats = seed_catalog(session)
        for seed in (seed_civic, seed_f150, seed_camry, seed_outback, seed_jetta):
            seed(session, cats)
        await session.commit()
    print("seeded 5 cars + maintenance intervals/history")
```

> **Why `TRUNCATE … RESTART IDENTITY CASCADE`, not a `DELETE` loop.** A plain `DELETE` clears the
> *rows* but leaves Postgres's id **sequences** advancing — so every reseed hands the cars fresh
> ids (6–10, then 11–15…), and the demo's hardcoded "the Civic is vehicle 1" quietly breaks.
> `RESTART IDENTITY` resets those counters to 1, so a reseed is *deterministic*: the Civic is always
> id 1. `CASCADE` truncates all the tables together regardless of FK direction, so you don't even
> need a delete order. (It's Postgres-specific — the portable-but-iddrifting version is
> `for t in reversed(Base.metadata.sorted_tables): await session.execute(delete(t))`. For a fixture
> harness, deterministic ids win.) And note what's gone: no `engine.begin()`, no
> `drop_all`/`create_all`. The seed never touches schema again.

> Update the import at the top of `seed.py`: drop `engine` (no longer used), add `text` from
> `sqlalchemy` and `date` from `datetime`, and pull in the new model names —
> `from .models import (Base, Inspection, InspectionItem, JobCategory, MaintenanceInterval,
> MaintenanceRecord, RepairOrder, Vehicle)`. (`Base` stays — `sorted_tables` reads off its metadata.)

**✓ CHECKPOINT (migrate once, then reseed freely):**
```sh
cd backend
uv run alembic upgrade head      # ensure the schema is present (no-op if already at head)
uv run python -m app.seed        # data only — re-run this anytime to reset the fixtures
cd ..
```
prints `seeded 5 cars …`. Spot-check in `psql`: `SELECT make, model, mileage FROM vehicle;` shows
five rows, and `SELECT COUNT(*) FROM maintenance_record;` is ≥ 6. Run `app.seed` twice — the row
counts stay the same, proving the clear-then-insert is idempotent.

---

## Substep 3 — The due/overdue logic, as a **pure function** (`maintenance.py`)

**This is the centerpiece of the phase** — the "reshape a data structure" problem in its natural
habitat. Same discipline as [grounding.py](../../backend/app/grounding.py) from Lesson 03: a new
module, its own imports, and the part that's *just logic* stays free of the database so you can
unit-test it with hand-built lists.

Create `backend/app/maintenance.py`. First the **pure** core — spelled out, because the
`defaultdict` + `max(key=…)` reshape is exactly what interviewers probe:

```python
from collections import defaultdict
from dataclasses import dataclass

DUE_SOON_WINDOW = 1_000   # within 1k mi of the due point → flag it as "due_soon"


@dataclass
class DueItem:
    job_category: str
    status: str                 # "overdue" | "due_soon" | "ok" | "never_done"
    last_mileage: int | None    # None when there's no record at all
    due_at_mileage: int | None
    miles_over: int             # >0 ⇒ overdue by this many miles; 0 otherwise


def compute_due(intervals, records, current_mileage: int) -> list[DueItem]:
    """Pure: (intervals, this car's records, its mileage) -> a due/overdue list. No DB."""
    # 1) GROUP the car's records by job-category name (the classic defaultdict reshape)
    by_cat: dict[str, list] = defaultdict(list)
    for r in records:
        by_cat[r.job_category.name].append(r)

    # 2) for each interval, judge the LATEST record against the current mileage
    out: list[DueItem] = []
    for iv in intervals:
        cat = iv.job_category.name
        recs = by_cat.get(cat, [])
        if not recs:                                    # never serviced → treat as a gap
            out.append(DueItem(cat, "never_done", None, None, 0))
            continue
        last = max(recs, key=lambda r: r.mileage)       # most-recent service = highest odometer
        due_at = last.mileage + iv.mileage_interval
        miles_over = current_mileage - due_at
        if miles_over >= 0:
            status = "overdue"
        elif miles_over >= -DUE_SOON_WINDOW:
            status = "due_soon"
        else:
            status = "ok"
        out.append(DueItem(cat, status, last.mileage, due_at, max(miles_over, 0)))
    return out
```

> **Read the two interview moves.** `defaultdict(list)` lets you `append` to a key that doesn't
> exist yet — no `if cat not in by_cat: by_cat[cat] = []` boilerplate. `max(recs, key=lambda r:
> r.mileage)` picks the latest service by a *computed* key — the single most-asked "reorganize"
> trick. State the complexity out loud: O(records + intervals).

Then the **fusion** — overdue maintenance *and* red inspection items become one ranked
recommendation list (the shape mirrors `compute_due`):

```python
@dataclass
class Recommendation:
    job: str
    reason: str
    severity: str               # "yellow" | "red"


def recommend(due: list[DueItem], red_items: list[str]) -> list[Recommendation]:
    """Fuse the maintenance gap with the red inspection findings into one ranked list."""
    recs: list[Recommendation] = []
    for d in due:
        if d.status == "overdue":
            recs.append(Recommendation(d.job_category, f"{d.miles_over} mi past interval", "red"))
        elif d.status in ("due_soon", "never_done"):
            recs.append(Recommendation(d.job_category, f"maintenance {d.status}", "yellow"))
    for name in red_items:
        recs.append(Recommendation(name, "inspection flagged red", "red"))
    # red first, yellow second — stable sort on a 0/1 key
    recs.sort(key=lambda r: 0 if r.severity == "red" else 1)
    return recs
```

Now the **IO half** — the loader that goes to Postgres and hands the pure functions their lists.
This is the `grounding.build_deps` pattern again: it's allowed to know the DB *and* the dataclass,
because bridging them is its whole job. Spelled out:

```python
from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from .models import (Inspection, InspectionItem, MaintenanceInterval,
                     MaintenanceRecord, RepairOrder, Vehicle)


async def load_state(session: AsyncSession, vehicle_id: int) -> list[DueItem]:
    """DB → compute_due. Loads the car (+ its history) and the global intervals."""
    vehicle = (
        await session.execute(
            select(Vehicle).where(Vehicle.id == vehicle_id).options(
                selectinload(Vehicle.maintenance).selectinload(MaintenanceRecord.job_category)
            )
        )
    ).scalar_one_or_none()
    if vehicle is None:
        raise HTTPException(status_code=404, detail="vehicle not found")
    intervals = (
        await session.execute(
            select(MaintenanceInterval).options(selectinload(MaintenanceInterval.job_category))
        )
    ).scalars().all()
    return compute_due(intervals, vehicle.maintenance, vehicle.mileage)


async def load_recommendations(session: AsyncSession, vehicle_id: int) -> list[Recommendation]:
    """The due list (reused) fused with this car's RED inspection items."""
    due = await load_state(session, vehicle_id)
    red = (
        await session.execute(
            select(InspectionItem.name)
            .join(Inspection).join(RepairOrder)
            .where(RepairOrder.vehicle_id == vehicle_id, InspectionItem.severity == "red")
        )
    ).scalars().all()
    return recommend(due, list(red))
```

> Notice the **two `selectinload` shapes** — the same tool you used at
> [main.py:46-49](../../backend/app/main.py#L46-L49). `selectinload(Vehicle.maintenance)` loads
> the 1-N history in one extra query; chaining `.selectinload(MaintenanceRecord.job_category)`
> then eager-loads each record's category, so `r.job_category.name` inside `compute_due` never
> fires a surprise lazy query (which, on an async session, would *error*, not just be slow).

**✓ CHECKPOINT (pure logic, zero DB):** prove `compute_due` works on hand-built objects —
```sh
cd backend && uv run python -c "
from types import SimpleNamespace as S
from app.maintenance import compute_due
iv  = [S(job_category=S(name='Oil Change'), mileage_interval=5_000)]
rec = [S(job_category=S(name='Oil Change'), mileage=64_000)]
print(compute_due(iv, rec, current_mileage=71_000))   # due_at 69k, now 71k → overdue by 2000
" && cd ..
```
prints `[DueItem(job_category='Oil Change', status='overdue', last_mileage=64000, due_at_mileage=69000, miles_over=2000)]`.
That it runs with **no FastAPI and no database** — on fake `SimpleNamespace` objects — is the
proof the logic is genuinely pure. (This is the unit test an interviewer would ask you to write.)

**✓ CHECKPOINT (loader, live DB):**
```sh
cd backend && uv run python -c "
import asyncio
from app.db import SessionLocal
from app.maintenance import load_recommendations
async def main():
    async with SessionLocal() as s:
        for vid in (1, 5):
            print(vid, await load_recommendations(s, vid))
asyncio.run(main())
" && cd ..
```
shows the Civic (vid 1) recommending Brake Service + the red brake-pad item, and the Jetta (vid 5)
leading with an overdue Oil Change.

---

## Substep 4 — Two endpoints (wire-only, into `schemas.py` + `main.py`)

**Why:** the front end can't import `DueItem`; it needs JSON. Two wire shapes and two one-line
routes — `main.py` stays *routing only*, exactly the placement rule from Lesson 03.

### 4a — wire shapes → `schemas.py`

The pure functions return **dataclasses**, and `from_attributes` reads a dataclass's attributes
just like an ORM object's — so these reuse your existing `_Orm` base at
[schemas.py:5-7](../../backend/app/schemas.py#L5-L7). Fill the field types:

```python
class DueItemOut(_Orm):
    job_category: str
    status: str
    last_mileage: int | None
    due_at_mileage: int | None
    miles_over: int

class RecommendationOut(_Orm):
    job: str
    reason: str
    severity: Literal["green", "yellow", "red"]   # _Orm + Literal — same as ItemOut at schemas.py:9
```

### 4b — the routes → `main.py`

Add the imports, then two routes that read like a sentence — *load, return*:

```python
# with the other imports:
from .maintenance import load_state, load_recommendations
from .schemas import DueItemOut, RecommendationOut   # alongside RepairOrderOut, DiagnosisOut, TurnRequest


@app.get("/vehicles/{vehicle_id}/maintenance-state", response_model=list[DueItemOut])
async def maintenance_state(vehicle_id: int, session: AsyncSession = Depends(get_session)):
    return await load_state(session, vehicle_id)


@app.get("/vehicles/{vehicle_id}/recommendations", response_model=list[RecommendationOut])
async def recommendations(vehicle_id: int, session: AsyncSession = Depends(get_session)):
    return await load_recommendations(session, vehicle_id)
```

You also need a **list endpoint** for the switcher to enumerate the open ROs — a tiny wire shape
and route:

```python
# schemas.py — a flat summary row for the switcher
class RepairOrderSummary(_Orm):
    id: int
    ro_number: str
    vehicle: VehicleOut          # reuse the VehicleOut you already have at schemas.py:15
```

> **One tiny addition to `VehicleOut`.** The maintenance/recommendation endpoints are keyed by
> *vehicle* id, but `VehicleOut` ([schemas.py:15-21](../../backend/app/schemas.py#L15-L21)) doesn't
> expose one — so the front end can't ask "recommendations for *this car*." Add `id: int` as its
> first field. Now every place that renders a vehicle (the switcher *and* the RO detail) carries the
> id the queries need, and you never have to guess that "RO id happens to equal vehicle id" (it only
> does by seeding coincidence — don't lean on it).

```python
# main.py — list every RO, newest first, vehicle eager-loaded
@app.get("/repair-orders", response_model=list[RepairOrderSummary])
async def list_repair_orders(session: AsyncSession = Depends(get_session)):
    stmt = select(RepairOrder).options(selectinload(RepairOrder.vehicle)).order_by(RepairOrder.id)
    return (await session.execute(stmt)).scalars().all()
```

**✓ CHECKPOINT (HTTP):** with the backend running (`uv run uvicorn app.main:app --reload` from
`backend/`) —
```sh
curl -s localhost:8000/repair-orders | python3 -m json.tool | head -n 20
curl -s localhost:8000/vehicles/1/recommendations | python3 -m json.tool
curl -s localhost:8000/vehicles/1/maintenance-state | python3 -m json.tool
```
the first lists five ROs; the others return the Civic's recommendations and due list as JSON.

---

## Substep 5 — The car switcher with **TanStack Query** (fake site)

**Why:** Phase 1's fake site fetched RO #1 with a hand-rolled `useEffect` + a `cancelled` flag
([fake-site/src/App.tsx:14-24](../../fake-site/src/App.tsx#L14-L24)). Five cars + three endpoints
would mean three of those, each re-fetching on every switch. **TanStack Query** replaces all of it:
declare *what* you want keyed by *which car*, and it handles loading, cancellation, and a **cache**
keyed by that id — so a car you've already viewed comes back instantly.

Install it and wrap the app once:

```sh
pnpm --filter fake-site add @tanstack/react-query
```

`fake-site/src/main.tsx` — one provider around the app (this is the new code vs. the 4-line
original at [main.tsx](../../fake-site/src/main.tsx)):

```tsx
import { createRoot } from 'react-dom/client';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { App } from './App';

const qc = new QueryClient();

createRoot(document.getElementById('root')!).render(
  <QueryClientProvider client={qc}>
    <App />
  </QueryClientProvider>,
);
```

Now rewrite `fake-site/src/App.tsx`. The **switcher** holds one piece of `useState` — *which RO is
selected* — and every `useQuery` keys off it. Spelled out, because the `queryKey` mental model is
the lesson:

```tsx
import { useState } from 'react';
import { useQuery } from '@tanstack/react-query';

const API = 'http://localhost:8000';
const get = (path: string) => fetch(API + path).then((r) => r.json());

type Summary = { id: number; ro_number: string; vehicle: { year: number; make: string; model: string } };

export function App() {
  const [roId, setRoId] = useState(1);

  // the list of cars for the switcher — fetched once, cached forever under ['ros']
  const ros = useQuery<Summary[]>({ queryKey: ['ros'], queryFn: () => get('/repair-orders') });

  // the selected RO — the KEY includes roId, so changing roId refetches (and caches per id)
  const ro = useQuery({ queryKey: ['ro', roId], queryFn: () => get(`/repair-orders/${roId}`) });
```

> **The whole TanStack idea in one line:** `queryKey: ['ro', roId]`. The key *is* the cache
> address. Bump `roId` and React Query looks for `['ro', 2]` — miss → it fetches and stores it;
> hit → it serves the cached car with **zero** network. No `cancelled` flag, no `useEffect`
> cleanup, no race when you click fast: stale in-flight requests for the old key are dropped for
> you. That deletion of [the Phase-1 boilerplate](../../fake-site/src/App.tsx#L14-L24) *is* the win.

Add the **maintenance + recommendations** queries, each keyed by the vehicle (the pattern is
identical to `ro` above). **All four `useQuery` calls must sit *above* any early `return`** — that's
React's Rules of Hooks: every render has to call the same hooks in the same order, so a hook after a
conditional `return` crashes the moment the condition flips. `vehicleId` isn't known until the RO
loads, so read it with optional chaining and let `enabled` defer the fetch:

```tsx
  // undefined until the RO loads → `enabled` makes these WAIT instead of hitting /vehicles/undefined/…
  const vehicleId = ro.data?.vehicle?.id;
  const maint = useQuery({ queryKey: ['maint', vehicleId], queryFn: () => get(`/vehicles/${vehicleId}/maintenance-state`), enabled: vehicleId != null });
  const recs  = useQuery({ queryKey: ['recs', vehicleId],  queryFn: () => get(`/vehicles/${vehicleId}/recommendations`),  enabled: vehicleId != null });

  // NOW the early return — after every hook has been called:
  if (ro.isLoading || !ro.data) return <p style={{ padding: 24 }}>Loading…</p>;
  const v = ro.data.vehicle;
```

And the render — the switcher buttons drive `setRoId`; everything else reads off the queries.
Keep the Phase-1 `data-field`/`data-severity` attributes **exactly** — the content script scrapes
them ([content/index.ts:7-27](../../extension/src/content/index.ts#L7-L27)):

```tsx
  return (
    <main id="ro" style={{ fontFamily: 'system-ui', padding: 24 }}>
      <nav style={{ marginBottom: 16 }}>
        {ros.data?.map((s) => (
          <button key={s.id} onClick={() => setRoId(s.id)}
                  style={{ marginRight: 8, fontWeight: s.id === roId ? 700 : 400 }}>
            {s.vehicle.year} {s.vehicle.make} {s.vehicle.model}
          </button>
        ))}
      </nav>

      <h1>Repair Order <span data-field="ro-number">{ro.data.ro_number}</span></h1>
      <span data-field="ro-id" hidden>{ro.data.id}</span>   {/* threaded id — Substep 6 */}
      <section id="vehicle">
        <span data-field="year">{v.year}</span> <span data-field="make">{v.make}</span>{' '}
        <span data-field="model">{v.model}</span> · VIN <span data-field="vin">{v.vin}</span> ·{' '}
        <span data-field="mileage">{v.mileage}</span> mi
      </section>
      <p id="concern">“{ro.data.customer_concern}”</p>

      <h2>Inspection</h2>
      <ul id="inspection">
        {ro.data.inspection.items.map((it: any, i: number) => (
          <li key={i} className="item" data-severity={it.severity}>
            <span data-field="group">{it.group}</span> —{' '}
            <span data-field="name">{it.name}</span>: <span data-field="note">{it.note}</span>
          </li>
        ))}
      </ul>

      <h2>What's due</h2>
      <ul>
        {maint.data?.filter((d: any) => d.status !== 'ok').map((d: any, i: number) => (
          <li key={i}>{d.job_category}: <strong>{d.status}</strong>
            {d.miles_over ? ` (${d.miles_over} mi over)` : ''}</li>
        ))}
      </ul>

      <h2>Recommendations</h2>
      <ul>
        {recs.data?.map((r: any, i: number) => (
          <li key={i} style={{ color: r.severity === 'red' ? '#c0392b' : '#b8860b' }}>
            <strong>{r.job}</strong> — {r.reason}
          </li>
        ))}
      </ul>
    </main>
  );
}
```

**✓ CHECKPOINT (the switcher):** `pnpm --filter fake-site dev`, open `localhost:5173`. Five
buttons across the top; click between cars and the RO, the "what's due" list, and the
recommendations all change. Click back to a car you've seen — it's **instant** (served from cache,
no spinner). Open DevTools → Network and watch: a revisit fires **no** request.

---

## Substep 6 — Thread the real RO id (stop hardcoding `1`)

**Why:** the side panel still posts `repair_order_id: 1` for *every* car
([sidepanel/App.tsx:69](../../extension/src/sidepanel/App.tsx#L69) and
[:81](../../extension/src/sidepanel/App.tsx#L81)). So the F-150's sound upload lands on the Civic's
RO. To make "each car drives its own path" *true*, the scraped RO must carry its id. Four small edits:

1. **`extension/src/shared/types.ts`** — add the id to the scraped shape:
```ts
export type ScrapedRO = {
  id: number;
  roNumber: string;
  concern: string;
  vehicle: { year: number; make: string; model: string; vin: string; mileage: number };
  items: { group: string; name: string; note: string; severity: Severity }[];
};
```

2. **`extension/src/content/index.ts`** — scrape the hidden field you added in Substep 5
   (it sits beside the other `text(...)` reads at [content/index.ts:16-27](../../extension/src/content/index.ts#L16-L27)):
```ts
  return {
    id: Number(text('[data-field="ro-id"]')),
    roNumber: text('[data-field="ro-number"]'),
    // …the rest unchanged…
```

3. **`extension/src/sidepanel/App.tsx`** — use `ro.id` instead of the literal `1` in both the upload
   handler and `askAgent`:
```tsx
   form.append('repair_order_id', String(ro.id));          // was '1'
   // …and in askAgent's body:
   body: JSON.stringify({ repair_order_id: ro.id }),       // was 1
```

> A subtlety worth saying out loud: `ro` is `null` until the scrape resolves, but both handlers
> only run from buttons that render *after* the `if (!ro) return …` guard at
> [sidepanel/App.tsx:105](../../extension/src/sidepanel/App.tsx#L105) — so `ro.id` is always
> defined where you read it. The guard is doing real work, not just showing a spinner.

**✓ CHECKPOINT (end-to-end, two cars):** `pnpm --filter extension build`, reload the extension.
On the fake site, switch to the **Jetta**, open the panel → it shows the Jetta's RO. Upload its
clip → the diagnosis is stored against RO-1005 (check `SELECT repair_order_id FROM diagnosis ORDER
BY id DESC LIMIT 1;` → 5, not 1). Switch to the **Civic**, repeat → lands on RO 1. The hardcode is gone.

---

## Phase 4 is done when…

You can switch among **five** cars on the fake site and each shows its own RO, its own **what's-due**
list, and its own **recommendations**; revisiting a car is instant (TanStack cache); and the side
panel acts on the **selected** car's RO, not a hardcoded one. The data spine is now wide enough for
Phase 5 to feed the **maintenance gap** into the agent as its third grounded input.

## Rust spots to watch

- 🏗️ same layering as Lesson 03: **pure logic** (`compute_due`, `recommend`) and **IO**
  (`load_state`, `load_recommendations`) live in `maintenance.py`; `main.py` only wires routes. The
  tell you got it right — `compute_due` runs in a plain `python -c` on `SimpleNamespace` objects,
  no DB.
- 🐍 `defaultdict(list)` to group, `max(seq, key=lambda …)` to pick the latest — the two reshape
  moves interviewers ask for. Be able to write both cold and state the O(n).
- 🐍 **async lazy-load is a trap.** Touching `record.job_category` without `selectinload`-ing it
  *raises* on an async session (it can't run the implicit query). Eager-load every relationship the
  pure function will read — chain `selectinload(A.b).selectinload(B.c)` for nested ones.
- 🐍 `from_attributes` (`_Orm`) reads **dataclass** attributes too, not just ORM rows — that's why
  `DueItemOut`/`RecommendationOut` can serialize the `DueItem`/`Recommendation` dataclasses directly.
- 🐘 **Alembic owns the schema; the seed owns data.** `create_all` is gone for good. New schema
  change ⇒ `alembic revision --autogenerate -m "…"` → *read the script* → `alembic upgrade head`.
  Reseeding data is now `python -m app.seed` (clear-then-insert), never a schema rebuild.
- 🐘 the async engine forces the **`-t async`** Alembic template (`async_engine_from_config`); a
  plain `alembic init` hands you a sync `env.py` that can't open an asyncpg connection.
- 🐘 reseed a *fixture* with `TRUNCATE … RESTART IDENTITY CASCADE`, not `DELETE` — `DELETE` leaves
  the id sequences advancing, so reseeds drift the ids (6–10, 11–15…) and "the Civic is vehicle 1"
  silently breaks. `RESTART IDENTITY` keeps reseeds deterministic; `CASCADE` skips FK ordering.
- ⚛️ `queryKey` **is** the cache address. Include every input the query depends on (`['ro', roId]`,
  `['maint', vehicleId]`) — leave one out and switching cars serves a stale neighbor. This replaces
  the manual `cancelled` flag *and* the race it guarded against.
- ⚛️ **Rules of Hooks:** every `useQuery`/`useState` goes *above* any early `return`, so the hook
  order is identical each render — a hook after a conditional `return` throws "rendered more hooks
  than during the previous render" the instant the condition flips. For a query whose input isn't
  ready yet (`vehicleId` before the RO loads), keep the hook up top and gate the *fetch* with
  `enabled: vehicleId != null`, not by moving the hook.
- ⚛️ keep the fake site's `data-field=` / `data-severity=` / new `data-field="ro-id"` attributes
  intact — the content script scrapes by exactly those selectors; rename one and the panel silently
  goes blank.
- 🔁 the contract's `shop` (multi-tenant) is deliberately cut — intervals are global. Naming the cut
  is the interview signal.

---

*Next: Lesson 05 — the full multi-turn workflow. Turn the single agent turn from Phase 3 into a
bounded state machine across 2–3 questions that converges on a typed, **priced** `Recommendation`
card — now grounded on all three inputs (sound + red items + this lesson's maintenance gap). Tell
me when the switcher works and the five cars each show their own recommendations, and I'll write it.*
