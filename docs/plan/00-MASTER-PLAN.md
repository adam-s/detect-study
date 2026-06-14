# Master Plan — Detect-Study Teaching Harness

> A 48-hour re-learning build. We reconstruct a *Detect-Auto-shaped* system from scratch —
> best-in-class stack, our own architecture — to refresh **Python, TypeScript, Chrome
> extension, Postgres, React**, and to have a real **AI workflow chat** story for the
> interview. This file is the map of phases and the build order.

> **Note — operating mode changed.** This repo started lesson-first (Claude wrote `.md`
> lessons; the human retyped the code). That mode is **retired**: Claude now implements the
> code directly, and **no new lessons are written.** The phase map below still stands; the
> "How the lessons work" section is kept only as a record of the old workflow.

---

## 0. North star

Build the loop from [01-DATA-CONTRACT.md](01-DATA-CONTRACT.md):

> A fake shop site shows a repair order + inspection → a Chrome extension scrapes it and
> opens a side-panel chat → you upload a car-sound clip → `sound-diagnostics/predict.py`
> names the fault → a **Pydantic AI agent**, grounded by the sound + inspection +
> maintenance history, runs a **multiple-choice diagnostic workflow** and converges on a
> priced recommendation.

The interview pitch: *"They were unhappy with their existing AI. Here's the same domain,
re-architected — grounded, typed, bounded-workflow agent instead of a free-text chatbot."*

---

## 1. Final stack (decided — best tool, not their tool)

| Layer | Choice | Why |
|---|---|---|
| Backend | **FastAPI** + Python 3.12, async | the job's stack; async is the modern default |
| ORM / DB | **SQLAlchemy 2.0 async** + **asyncpg** + **Postgres** + **Alembic** | typed 2.0 ORM is the current best; Alembic for real migrations |
| Models | **Pydantic v2** | request/response + agent I/O validation |
| AI core | **Pydantic AI** agent, **SSE** streaming, best **Claude** model | typed, grounded, tool-using; matches the docs you already wrote |
| Sound | wrap existing **`sound-diagnostics/app/predict.py`** | audio → fault, already built |
| Fake site | **React + Vite + TS** + TanStack Query | refreshes React; stands in for Tekmetric/Shop-Ware |
| Extension | **hnswered substrate** (Vite + Rollup MV3) + **React** side panel | your preferred substrate; React swap refreshes React |
| Mono-repo | one folder, `pnpm` workspaces for TS, `uv` for Python | keep it all in `detect-study/` |

**Extension substrate note:** reuse hnswered's
[vite.config.ts](vscode://file/Users/adamsohn/Projects/hnswered/vite.config.ts) exactly
(multi-entry `background` + `sidepanel.html`, `closeBundle` copies `manifest.json`/`icons`
and flattens the html, `src/{background,sidepanel,shared}` layout). The **only** change:
swap `@sveltejs/vite-plugin-svelte` → `@vitejs/plugin-react`, and add a **content script**
entry + `host_permissions` for the fake site (hnswered has no content script — it polls
APIs; we scrape a page, so this is the one new substrate piece).

---

## 2. How the lessons worked (pedagogy) — retired

> **Historical.** This describes the old lesson-first workflow, now retired (see the note at
> the top). Claude implements the code directly today; no new lessons are written. Kept as a
> record of how the early phases were built.

You said: *"I don't remember anything — spell it out at the start, I type it in and hope
the synapses fire."* So lessons use **worked examples that fade**:

- **Phases 0–2 (cold start):** the lesson gives the **full code**, line-by-line *why*, and
  a "now type it yourself" block. You retype it — typing re-fires motor + recall memory.
- **Phases 3–4 (warming up):** lesson gives a **skeleton with the hard lines filled, the
  rote lines blanked** (fill-in-the-blank). You complete it.
- **Phase 5 (recall):** lesson is a **recall card** only — checklist + `file:line` refs
  into the real codebases, like your existing
  [BASIC_PYTHON_PATTERNS.md](vscode://file/Users/adamsohn/Projects/detect-study/docs/pydantic/BASIC_PYTHON_PATTERNS.md) /
  [ADVANCED_PYTHON_PATTERNS.md](vscode://file/Users/adamsohn/Projects/detect-study/docs/pydantic/ADVANCED_PYTHON_PATTERNS.md).
  You write it from memory.

Every lesson ends with a **"recall card"** (the terse checklist) so re-review is fast on
interview morning. Lessons live in `docs/lessons/<phase>-<slug>.md`.

---

## 3. Build order — vertical slice first

The whole point: **something demoable end-to-end as early as possible**, then widen. One
car walks the entire path before we add the other four.

```
PHASE 0  Substrate          ── repo, docker Postgres, FastAPI skeleton, ext build runs
PHASE 1  One car, end-to-end ── 1 vehicle/RO/inspection scraped into the side panel  ◀ first demo
PHASE 2  Sound → fault       ── upload a clip, predict.py names the fault, show it
PHASE 3  The agent (1 turn)  ── Pydantic AI emits one grounded multiple-choice turn (SSE)
PHASE 4  Widen the data      ── 5 cars, full maintenance history, recommendations
PHASE 5  Full workflow       ── multi-turn MC, typed recommendation + pricing, polish, demo script
```

48h timebox (rough): **Day 1 AM** P0+P1 · **Day 1 PM** P2+P3 start · **Day 2 AM** P3+P4 ·
**Day 2 PM** P5 + rehearse the demo + the talking points.

---

## 4. The phases (goal · deliverable · skills to recall)

Each phase lists the **skills to recall**, tagged by language, with a pointer to where the
concept already appears (your pattern docs, the useEffect guide, or the codebases). The
full lesson docs expand these later.

### PHASE 0 — Substrate
- **Goal:** everything boots; nothing does anything yet.
- **Deliverable:** `docker compose up` gives Postgres; `uvicorn` serves `GET /health`;
  `pnpm build` produces a loadable (empty) extension; React fake-site dev server runs.
- **Recall:**
  - 🐍 venv/`uv`, project layout, `FastAPI()` app, one route, `uvicorn` — *control flow basics*
  - 🐘 Postgres in Docker, connection URL, `psql` smoke test
  - 🔷 `pnpm` workspace, `tsconfig`, the hnswered `vite.config.ts` substrate (read it line by line)
  - 🧩 MV3 `manifest.json` anatomy: `service_worker`, `side_panel`, `permissions`, `host_permissions`
  - ⚛️ Vite + React entry (`main.tsx`, `createRoot`)

### PHASE 1 — One car, end-to-end (first demo)
- **Goal:** the thinnest full path — DB row → API → fake site → scraped → side panel.
- **Deliverable:** load the extension on the fake site, side panel shows the 2016 Civic's
  RO + brake inspection.
- **Recall:**
  - 🐍 SQLAlchemy 2.0 `DeclarativeBase`, `Mapped`, `mapped_column`, `relationship` — model
    `vehicle`/`repair_order`/`inspection*` from [01-DATA-CONTRACT.md](01-DATA-CONTRACT.md)
  - 🐍 async session, one seed script, `GET /repair-orders/{id}` returning nested Pydantic
    models — *classes, comprehensions to shape the response* ([BASIC §1, §3](vscode://file/Users/adamsohn/Projects/detect-study/docs/pydantic/BASIC_PYTHON_PATTERNS.md))
  - 🐘 1:N relationships, a foreign key, one Alembic migration
  - ⚛️ React component renders the RO; `fetch` in a `useEffect` (read the
    [useEffect guide](https://overreacted.io/a-complete-guide-to-useeffect/) — deps array,
    cleanup, the "every render has its own props/state" mental model)
  - 🧩 **content script**: `document.querySelector` scrape of the fake site's DOM; the
    `waitForElement`/`MutationObserver` pattern (report §6.5) for SPA timing
  - 🧩 **messaging**: content script → side panel via `chrome.runtime.sendMessage`/port
  - 🔷 a typed `api.ts` client (mirror hnswered `src/sidepanel/lib/api.ts`), shared `types.ts`

### PHASE 2 — Sound → fault
- **Goal:** upload a clip, get a structured diagnosis.
- **Deliverable:** side-panel upload button → `POST /sound/upload` → runs `predict.py` →
  shows verdict + top causes for the Civic's brake-grind clip.
- **Recall:**
  - 🐍 FastAPI file upload (`UploadFile`), saving to disk, calling `predict.py` (subprocess
    or import), storing `diagnosis` JSONB — *`with` / `try-finally` cleanup* ([BASIC §5](vscode://file/Users/adamsohn/Projects/detect-study/docs/pydantic/BASIC_PYTHON_PATTERNS.md))
  - 🐍 read `predict.py` and understand its output shape (`fault_probability`, `verdict`,
    `top_causes`) — *that JSON is the contract*
  - ⚛️ React file input, `FormData`, upload state (loading/error/done), conditional render
  - 🔷 typed upload response, narrowing the union of states
  - ⚖️ decision to record in the lesson: run `predict.py` live (real, slow) vs. cache a
    precomputed diagnosis per seed clip (fast demo) — recommend **live with a cache fallback**

### PHASE 3 — The agent, one turn (centerpiece begins)
- **Goal:** Pydantic AI emits **one** grounded multiple-choice turn over SSE.
- **Deliverable:** given the Civic's sound diagnosis + red brake item, the agent streams a
  question with 3 clickable choices into the side panel.
- **Recall:**
  - 🐍 **Pydantic AI** `Agent`, `deps_type`, `output_type`, a `@agent.tool` — grounding the
    agent with the sound diagnosis + inspection (ADVANCED docs:
    [dataclasses/generics](vscode://file/Users/adamsohn/Projects/detect-study/docs/pydantic/ADVANCED_PYTHON_PATTERNS.md))
  - 🐍 a typed turn model: `Question { text; choices: list[Choice] }` via Pydantic +
    `Literal` discriminators ([ADVANCED §9, §10](vscode://file/Users/adamsohn/Projects/detect-study/docs/pydantic/ADVANCED_PYTHON_PATTERNS.md))
  - 🐍 **async generators + SSE** — stream the turn (`StreamingResponse`, `async def … yield`)
    ([ADVANCED §16](vscode://file/Users/adamsohn/Projects/detect-study/docs/pydantic/ADVANCED_PYTHON_PATTERNS.md))
  - ⚛️ consume SSE in React (`EventSource`/fetch stream), render choice buttons, on click
    POST the selection — *`useEffect` cleanup to close the stream* (useEffect guide again)
  - 🔷 a discriminated-union message type shared FE/BE

### PHASE 4 — Widen the data
- **Goal:** all 5 cars, full history, real recommendations.
- **Deliverable:** seed the 5 fixtures; `maintenance-state` + `recommendations` endpoints
  compute what's due; each car picks its own sound bite.
- **Recall:**
  - 🐍 the "reorganize a data structure" cluster — group history by `job_category`,
    compute due/overdue (`defaultdict`, `max(key=)`, comprehensions) ([BASIC §3, §2](vscode://file/Users/adamsohn/Projects/detect-study/docs/pydantic/BASIC_PYTHON_PATTERNS.md))
  - 🐍 the recommendation logic as a pure function (intervals vs mileage vs history)
  - 🐘 seed-data script for 5 cars; querying with joins/`selectinload`
  - ⚛️ a car switcher; TanStack Query caching (`useQuery` keys, invalidation)

### PHASE 5 — Full workflow + polish
- **Goal:** multi-turn MC workflow converging to a typed, priced recommendation.
- **Deliverable:** click through 2–3 questions → final `Recommendation` card with price;
  rehearsed demo + talking points.
- **Recall:**
  - 🐍 workflow **state machine** across turns (`chat_session.state` JSONB, `match`/`case`
    on turn kind) ([ADVANCED §19](vscode://file/Users/adamsohn/Projects/detect-study/docs/pydantic/ADVANCED_PYTHON_PATTERNS.md))
  - 🐍 final typed `Recommendation` output from the agent + pricing lookup
  - 🐍 guard clauses / early returns to keep turn logic flat ([BASIC §4](vscode://file/Users/adamsohn/Projects/detect-study/docs/pydantic/BASIC_PYTHON_PATTERNS.md))
  - ⚛️ render the conversation history + final card; loading/error polish
  - 🗣️ **the interview narrative** — write the "why this architecture" half-page

---

## 5. Definition of done (the demo script)

1. Open the fake shop site on the 2016 Civic's repair order.
2. `Alt+D` opens the side panel — it shows the scraped RO + red brake inspection.
3. Upload the brake-grind clip → "likely fault, cause: brakes."
4. The agent asks 2–3 multiple-choice questions (you click "pretend mechanic" answers).
5. It outputs a priced recommendation card.
6. Switch to a different car, different sound, different path — to show it generalizes.

If all six work for **two** cars, the harness succeeded — you've touched every skill and
you have a real system to talk through.

---

## 6. What we are deliberately NOT doing

Auth, real Tekmetric/Shop-Ware integration, the sync/offline engine, OAuth, multi-tenant
resolution, OpenTelemetry, real pricing sources, production deploy. All noted in the
report; all out of scope for a 48h recall harness. Say so out loud in the interview — it
shows you know where the edges are.

---

*Next step (separate from this plan): write `docs/lessons/00-*.md` for Phase 0 in the
"spell-it-out, then retype" format. We design lessons one phase ahead of where you're
coding.*
