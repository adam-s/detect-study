# Lesson 01 — First wire-up (Phase 1), spelled out

> Companion to [00-MASTER-PLAN.md](../plan/00-MASTER-PLAN.md) Phase 1 and the spine in
> [01-DATA-CONTRACT.md](../plan/01-DATA-CONTRACT.md). Phase 0 made five things *boot*;
> this lesson makes them *talk to each other* for the first time.
>
> **The slice:** one car — the 2016 Honda Civic — flows all the way through:
>
> ```
> Postgres row ──▶ FastAPI /repair-orders/1 ──▶ fake "shop" site renders it
>                                                      │  (content script scrapes the DOM)
>                                                      ▼
>                                          side panel shows the RO + red brake item
> ```
>
> **HOW TO USE THIS LESSON.** Same as 00 — don't copy-paste, **type every block**, read
> the *why*, run the `✓ CHECKPOINT`, then move on. Run from the repo root unless told
> otherwise: `cd /Users/adamsohn/Projects/detect-study`.
>
> **Two deliberate simplifications for the slice:**
> 1. We create tables with `Base.metadata.create_all`, **not Alembic** — migrations arrive in
>    Phase 4 once the schema stops moving (Lesson 04, Substep 1b). Hand-rolling migrations over a
>    schema you're still designing is wasted work. *(This one we do upgrade.)*
> 2. We collapse `inspection_group` into a `group` *string field* on the item — and **keep** it
>    that way. The data contract models it as its own table, but a separate `inspection_group`
>    buys the demo nothing, so Phase 4 widens the *maintenance* side instead and leaves this
>    collapse in place. Naming the cut is the point, not un-doing it.

---

## Substep 1 — The data model (SQLAlchemy 2.0, async)

**Why:** the database is the spine. We model four tables from the data contract —
`vehicle → repair_order → inspection → inspection_item` — using the modern **typed** ORM
(`Mapped[...]` + `mapped_column`), which gives you editor autocomplete on every column.

First add the deps (from `backend/`):
```sh
cd backend
uv add sqlalchemy asyncpg python-dotenv greenlet
cd ..
```

> `greenlet` is what lets SQLAlchemy's async engine suspend the synchronous DB driver and
> yield to the event loop. It's an *optional* SQLAlchemy install that doesn't always
> auto-resolve — leave it out and the first `engine.begin()` dies with
> *"the greenlet library is required to use this function."*

**`backend/app/db.py`** — the engine + session factory (the async plumbing):
```python
import os

from dotenv import load_dotenv
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

load_dotenv()  # reads backend/.env when you run from backend/

DATABASE_URL = os.environ["DATABASE_URL"]

# echo=True prints every SQL statement — flip it on when you want to SEE the queries.
engine = create_async_engine(DATABASE_URL, echo=False)

# expire_on_commit=False: keep attributes readable AFTER commit (no surprise re-query).
SessionLocal = async_sessionmaker(engine, expire_on_commit=False)
```

**`backend/app/models.py`** — the four tables:
```python
from sqlalchemy import ForeignKey, String
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


class Base(DeclarativeBase):
    """All models inherit from this; it carries the shared metadata/registry."""


class Vehicle(Base):
    __tablename__ = "vehicle"
    id: Mapped[int] = mapped_column(primary_key=True)
    vin: Mapped[str] = mapped_column(String(17), unique=True)
    year: Mapped[int]
    make: Mapped[str]
    model: Mapped[str]
    mileage: Mapped[int]
    # one vehicle has many repair orders (the attribute is named singular in this codebase):
    repair_order: Mapped[list["RepairOrder"]] = relationship(back_populates="vehicle")


class RepairOrder(Base):
    __tablename__ = "repair_order"
    id: Mapped[int] = mapped_column(primary_key=True)
    ro_number: Mapped[str]
    vehicle_id: Mapped[int] = mapped_column(ForeignKey("vehicle.id"))
    customer_concern: Mapped[str]
    odometer: Mapped[int]
    vehicle: Mapped["Vehicle"] = relationship(back_populates="repair_order")
    # one RO has exactly one inspection (uselist=False makes it 1-to-1):
    inspection: Mapped["Inspection"] = relationship(back_populates="repair_order", uselist=False)


class Inspection(Base):
    __tablename__ = "inspection"
    id: Mapped[int] = mapped_column(primary_key=True)
    repair_order_id: Mapped[int] = mapped_column(ForeignKey("repair_order.id"))
    repair_order: Mapped["RepairOrder"] = relationship(back_populates="inspection")
    items: Mapped[list["InspectionItem"]] = relationship(back_populates="inspection")


class InspectionItem(Base):
    __tablename__ = "inspection_item"
    id: Mapped[int] = mapped_column(primary_key=True)
    inspection_id: Mapped[int] = mapped_column(ForeignKey("inspection.id"))
    group: Mapped[str]                       # "Brakes", "Tires" — collapsed group (see note)
    name: Mapped[str]
    severity: Mapped[str]                    # 'green' | 'yellow' | 'red' (DVI vocab)
    note: Mapped[str] = mapped_column(default="")
    inspection: Mapped["Inspection"] = relationship(back_populates="items")
```

Read the relationships out loud: every `relationship` has a matching `back_populates` on
the other side — that's the bidirectional link. The `ForeignKey("vehicle.id")` is the
actual DB column; the `relationship(...)` is the Python-side convenience that loads the
related object.

**✓ CHECKPOINT:** `cd backend && uv run python -c "import app.models"` imports with no
error (proves the mappings are valid). `cd ..` when done.

---

## Substep 2 — Create the tables + seed the Civic

**Why:** one script that (re)builds the schema and inserts the one fixture. Re-runnable so
you can iterate.

**`backend/app/seed.py`:**
```python
import asyncio

from .db import SessionLocal, engine
from .models import Base, Inspection, InspectionItem, RepairOrder, Vehicle


async def main() -> None:
    # rebuild the schema from scratch (slice-only; Alembic replaces this in Phase 4)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
        await conn.run_sync(Base.metadata.create_all)

    async with SessionLocal() as session:
        civic = Vehicle(
            vin="1HGCV1F30JA000001", year=2016, make="Honda", model="Civic", mileage=98_000
        )
        ro = RepairOrder(
            ro_number="RO-1001",
            vehicle=civic,
            customer_concern="grinding when braking",
            odometer=98_000,
        )
        # building the object graph by ASSIGNMENT — SQLAlchemy wires the FKs for us:
        Inspection(
            repair_order=ro,
            items=[
                InspectionItem(group="Brakes", name="Front brake pads", severity="red", note="2mm remaining"),
                InspectionItem(group="Brakes", name="Rotors", severity="yellow", note="light scoring"),
                InspectionItem(group="Tires", name="Tread depth", severity="green", note="6/32"),
            ],
        )
        session.add(civic)          # adding the root cascades to ro + inspection + items
        await session.commit()
    print("seeded RO-1001 (2016 Honda Civic, red front brakes)")


if __name__ == "__main__":
    asyncio.run(main())
```

Run it (make sure `docker compose up -d` from Phase 0 is still up):
```sh
cd backend && uv run python -m app.seed && cd ..
```

**✓ CHECKPOINT:**
```sh
docker compose exec -T db psql -U detect -d detect -c \
  "select ro_number, customer_concern from repair_order;"
```
shows `RO-1001 | grinding when braking`.

---

## Substep 3 — Serve it: `GET /repair-orders/{id}`

**Why:** turn the rows into JSON the fake site can fetch. Two new ideas:
**Pydantic response schemas** (shape + validation of what goes out) and **`selectinload`**
(eager-load relationships — *required* in async, because lazy loading would trigger hidden
IO outside the await).

**`backend/app/schemas.py`** — the response shape (nested, mirroring the data contract):
```python
from typing import Literal

from pydantic import BaseModel, ConfigDict


class _Orm(BaseModel):
    # from_attributes lets Pydantic read ORM objects (ro.vehicle.year), not just dicts.
    model_config = ConfigDict(from_attributes=True)


class ItemOut(_Orm):
    group: str
    name: str
    severity: Literal["green", "yellow", "red"]   # the closed union — you drilled this in worksheet 02 §5
    note: str


class VehicleOut(_Orm):
    vin: str
    year: int
    make: str
    model: str
    mileage: int


class InspectionOut(_Orm):
    items: list[ItemOut]


class RepairOrderOut(_Orm):
    id: int
    ro_number: str
    customer_concern: str
    odometer: int
    vehicle: VehicleOut
    inspection: InspectionOut
```

**`backend/app/main.py`** — replace the Phase-0 file with this:
```python
from collections.abc import AsyncGenerator

from fastapi import Depends, FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from .db import SessionLocal
from .models import Inspection, RepairOrder
from .schemas import RepairOrderOut

app = FastAPI(title="detect-study backend")

# the fake site (5173) is a different origin than the API (8000) → allow it
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_methods=["*"],
    allow_headers=["*"],
)


async def get_session() -> AsyncGenerator[AsyncSession, None]:
    # a yield-based dependency: FastAPI runs up to `yield` to get the session, hands it to
    # the route, then resumes after `yield` to close it. Because it yields, the return type
    # is an async GENERATOR, not AsyncSession.
    async with SessionLocal() as session:
        yield session


@app.get("/health")
def health() -> dict[str, bool]:
    return {"ok": True}


@app.get("/repair-orders/{ro_id}", response_model=RepairOrderOut)
async def get_repair_order(ro_id: int, session: AsyncSession = Depends(get_session)):
    stmt = (
        select(RepairOrder)
        .where(RepairOrder.id == ro_id)
        .options(
            selectinload(RepairOrder.vehicle),
            # chained eager-load: RO → inspection → its items
            selectinload(RepairOrder.inspection).selectinload(Inspection.items),
        )
    )
    ro = (await session.execute(stmt)).scalar_one_or_none()
    if ro is None:
        raise HTTPException(status_code=404, detail="repair order not found")
    return ro   # FastAPI serializes it through RepairOrderOut for us
```

Run it:
```sh
cd backend && uv run uvicorn app.main:app --reload   # leave running; new terminal for the rest
```

**✓ CHECKPOINT:** `curl -s localhost:8000/repair-orders/1` returns nested JSON with
`"customer_concern": "grinding when braking"` and an `inspection.items` array whose first
item has `"severity": "red"`.

---

## Substep 4 — The fake shop site renders the RO

**Why:** this React page is the **Tekmetric stand-in** — the page a tech is "looking at."
It fetches the RO from the backend and renders it with a **scrapeable DOM** (stable
`data-field` attributes the content script will read).

**`fake-site/src/App.tsx`** — replace the Phase-0 stub:
```tsx
import { useEffect, useState } from 'react';

type Item = { group: string; name: string; severity: string; note: string };
type RO = {
  ro_number: string;
  customer_concern: string;
  odometer: number;
  vehicle: { vin: string; year: number; make: string; model: string; mileage: number };
  inspection: { items: Item[] };
};

export function App() {
  const [ro, setRo] = useState<RO | null>(null);

  // run once on mount. The cleanup `cancelled` flag avoids setting state after unmount —
  // the race-condition guard from the useEffect guide (overreacted.io/a-complete-guide-to-useeffect).
  useEffect(() => {
    let cancelled = false;
    fetch('http://localhost:8000/repair-orders/1')
      .then((r) => r.json())
      .then((data: RO) => {
        if (!cancelled) setRo(data);
      });
    return () => {
      cancelled = true;
    };
  }, []); // [] = "no dependencies" → effect runs once, never re-runs

  if (!ro) return <p>Loading…</p>;
  const v = ro.vehicle;

  return (
    <main id="ro" style={{ fontFamily: 'system-ui', padding: 24 }}>
      <h1>
        Repair Order <span data-field="ro-number">{ro.ro_number}</span>
      </h1>
      <section id="vehicle">
        <span data-field="year">{v.year}</span> <span data-field="make">{v.make}</span>{' '}
        <span data-field="model">{v.model}</span> · VIN <span data-field="vin">{v.vin}</span> ·{' '}
        <span data-field="mileage">{v.mileage}</span> mi
      </section>
      <p id="concern">“{ro.customer_concern}”</p>
      <h2>Inspection</h2>
      <ul id="inspection">
        {ro.inspection.items.map((it, i) => (
          <li key={i} className="item" data-severity={it.severity}>
            <span data-field="group">{it.group}</span> —{' '}
            <span data-field="name">{it.name}</span>: <span data-field="note">{it.note}</span>
          </li>
        ))}
      </ul>
    </main>
  );
}
```

Run the fake site (new terminal):
```sh
pnpm --filter fake-site dev
```

**✓ CHECKPOINT:** `http://localhost:5173` shows the Civic's RO, the concern, and three
inspection items. The brake-pad row is `data-severity="red"` (inspect it in DevTools).

---

## Substep 5 — The content script scrapes the page

**Why:** this is the heart of the extension — reading the DOM of a page you don't own,
exactly like the real Detect Auto reads Tekmetric. It's a **new build entry** (the one new
piece of the substrate), and it must be **self-contained** (no runtime imports — content
scripts can't be ES modules, so importing runtime code would break it; importing *types*
is fine because they're erased).

**`extension/src/shared/types.ts`** — the shared shape (types only):
```ts
export type Severity = 'green' | 'yellow' | 'red';

export type ScrapedRO = {
  roNumber: string;
  concern: string;
  vehicle: { year: number; make: string; model: string; vin: string; mileage: number };
  items: { group: string; name: string; note: string; severity: Severity }[];
};
```

**`extension/src/content/index.ts`** — scrape + answer requests from the panel:
```ts
import type { ScrapedRO } from '../shared/types';

function scrape(): ScrapedRO | null {
  const root = document.getElementById('ro');
  if (!root) return null; // not a shop-RO page

  const text = (sel: string, el: Element = root) =>
    el.querySelector(sel)?.textContent?.trim() ?? '';

  const items = [...root.querySelectorAll('.item')].map((li) => ({
    group: text('[data-field="group"]', li),
    name: text('[data-field="name"]', li),
    note: text('[data-field="note"]', li),
    severity: (li.getAttribute('data-severity') ?? 'green') as ScrapedRO['items'][number]['severity'],
  }));

  return {
    roNumber: text('[data-field="ro-number"]'),
    concern: text('#concern').replace(/[“”"]/g, ''),
    vehicle: {
      year: Number(text('[data-field="year"]')),
      make: text('[data-field="make"]'),
      model: text('[data-field="model"]'),
      vin: text('[data-field="vin"]'),
      mileage: Number(text('[data-field="mileage"]')),
    },
    items,
  };
}

// The panel asks "GET_RO"; we scrape on demand and reply. Answering on demand (vs pushing)
// avoids the classic race where the panel isn't open yet when the page loads.
chrome.runtime.onMessage.addListener((msg, _sender, sendResponse) => {
  if (msg?.type === 'GET_RO') {
    sendResponse(scrape());
  }
  return true; // keep the message channel open
});
```

**Update `extension/src/background/index.ts`** — unchanged from Phase 0; leave it.

**Update `extension/manifest.json`** — add the content script, its host permission, and
`tabs` (so the panel can find the active tab):
```json
{
  "manifest_version": 3,
  "name": "Detect Study",
  "version": "0.0.1",
  "description": "Study harness side panel.",
  "permissions": ["sidePanel", "storage", "tabs"],
  "host_permissions": ["http://localhost:5173/*"],
  "background": { "service_worker": "background.js", "type": "module" },
  "action": { "default_title": "Detect Study" },
  "side_panel": { "default_path": "sidepanel.html" },
  "content_scripts": [
    { "matches": ["http://localhost:5173/*"], "js": ["content.js"], "run_at": "document_idle" }
  ]
}
```

**Update `extension/vite.config.ts`** — add the `content` entry and give it a stable name
(like `background`). Two small edits:
```ts
//   in rollupOptions.input, add the content entry:
      input: {
        background: resolve(__dirname, 'src/background/index.ts'),
        content: resolve(__dirname, 'src/content/index.ts'),   // ← new
        sidepanel: resolve(__dirname, 'src/sidepanel/sidepanel.html'),
      },
//   and in output.entryFileNames, give content a fixed filename too:
      entryFileNames: (chunk) =>
        chunk.name === 'background' ? 'background.js'
        : chunk.name === 'content' ? 'content.js'      // ← new
        : 'assets/[name]-[hash].js',
```
> If the build ever splits `content.js` into a shared chunk (because you imported runtime
> code into it), the content script will fail to load. Keep `content/index.ts` importing
> **types only**. That's the one rule.

**✓ CHECKPOINT:** `pnpm --filter extension build` succeeds and `extension/dist/content.js`
exists (a single self-contained file).

---

## Substep 6 — The side panel shows the scraped RO

**Why:** close the loop. On open, the panel finds the active tab, asks its content script
for the RO, and renders it — including coloring the **red** inspection items, which is what
the agent will key off in Phase 3.

**`extension/src/sidepanel/App.tsx`** — replace the "hello" stub:
```tsx
import { useEffect, useState } from 'react';
import type { ScrapedRO } from '../shared/types';

const COLOR: Record<string, string> = { red: '#c0392b', yellow: '#b8860b', green: '#2e7d32' };

export function App() {
  const [ro, setRo] = useState<ScrapedRO | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let cancelled = false;
    (async () => {
      const [tab] = await chrome.tabs.query({ active: true, currentWindow: true });
      if (!tab?.id) return setError('No active tab.');
      try {
        // chrome.tabs.sendMessage returns a Promise in MV3 — reaches the content script
        const scraped: ScrapedRO | null = await chrome.tabs.sendMessage(tab.id, { type: 'GET_RO' });
        if (!cancelled) scraped ? setRo(scraped) : setError('No repair order on this page.');
      } catch {
        if (!cancelled) setError('Open the fake shop site (localhost:5173), then reopen this panel.');
      }
    })();
    return () => {
      cancelled = true; // don't setState after the panel closes
    };
  }, []);

  if (error) return <p style={{ padding: 16 }}>{error}</p>;
  if (!ro) return <p style={{ padding: 16 }}>Reading the page…</p>;

  return (
    <div style={{ fontFamily: 'system-ui', padding: 16 }}>
      <h2>{ro.roNumber}</h2>
      <p>
        {ro.vehicle.year} {ro.vehicle.make} {ro.vehicle.model} · {ro.vehicle.mileage.toLocaleString()} mi
      </p>
      <p style={{ fontStyle: 'italic' }}>“{ro.concern}”</p>
      <h3>Inspection</h3>
      <ul style={{ listStyle: 'none', padding: 0 }}>
        {ro.items.map((it, i) => (
          <li key={i} style={{ borderLeft: `4px solid ${COLOR[it.severity]}`, padding: '4px 8px', margin: '4px 0' }}>
            <strong>{it.group}</strong> — {it.name} <em>({it.note})</em>
          </li>
        ))}
      </ul>
    </div>
  );
}
```

Rebuild and reload:
```sh
pnpm --filter extension build
```
Then in `chrome://extensions`, click the **reload** ↻ on the Detect Study card.

**✓ CHECKPOINT (the whole slice):**
1. Open `http://localhost:5173` (the fake shop).
2. Click the extension icon to open the side panel.
3. The panel shows **RO-1001**, the Civic, the concern, and three inspection items — the
   front-brake row with a **red** left border.

If the panel says "Open the fake shop site…", you opened the panel on a different tab —
switch to the 5173 tab and reopen. (That message *is* the error path working.)

---

## Phase 1 is done when…

The full chain renders the Civic in the side panel:

> Postgres row → `/repair-orders/1` JSON → fake site DOM → content-script scrape → side panel.

You just touched **every** skill in one slice: SQLAlchemy models + async sessions, a
Pydantic-typed FastAPI endpoint with eager loading, a React page with a `useEffect` fetch,
DOM scraping in a content script, `chrome.tabs` messaging, and a React panel that narrows a
discriminated `Severity` union into colored rows.

## Rust spots to watch

- 🐍 **async lazy-load trap:** forget `selectinload` and you'll get a `MissingGreenlet` /
  lazy-load error the moment Pydantic touches `ro.vehicle`. In async, eager-load everything
  you serialize.
- 🐍 `from_attributes=True` is what lets Pydantic read ORM objects; without it you get a
  validation error feeding the model an object instead of a dict.
- ⚛️ a `useEffect` callback **can't be `async`** directly (it would return a Promise, not a
  cleanup fn) — wrap an async IIFE inside, like both files above.
- 🧩 the content script reaches the panel only through `chrome.runtime`/`chrome.tabs`
  messaging — they're isolated worlds; you can't call one's functions from the other.
- 🧩 after editing extension code you must **rebuild AND hit reload** ↻ in `chrome://extensions`.

---

*Next: Lesson 02 — the sound upload. `POST /sound/upload` wraps `sound-diagnostics/predict.py`,
the panel gets an upload button, and the Civic's brake-grind clip comes back as a structured
fault. Tell me when the slice renders and I'll write it.*
