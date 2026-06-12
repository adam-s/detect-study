# Step 1 — Substrate (Phase 0), Guided

> The first build step from [00-MASTER-PLAN.md](00-MASTER-PLAN.md). **Goal: everything
> boots; nothing does anything yet.** This is the lowest-risk place to knock off rust —
> it's mostly environment + config, almost no logic — so it's where you rebuild the muscle
> of "make a project run" before Phase 1 asks you to *think*.
>
> This is the **plan** (ordered substeps + checkpoints). The line-by-line **lesson** that
> spells out each file comes next, per our pedagogy. Follow the checkpoints; when all six
> are green you're done with Step 1.

---

## The target layout (what we're building toward)

```
detect-study/
  backend/             FastAPI + SQLAlchemy 2.0 async + Alembic   (uv project)   ← substep 2
  fake-site/           React + Vite + TS  (the Tekmetric stand-in)               ← substep 5
  extension/           hnswered substrate + React side panel + content script    ← substep 4
  docker-compose.yml   Postgres                                                  ← substep 3
  sound-diagnostics/   (already here) the audio→fault model
  worksheets/          (already here) Python skill drills
  docs/                plan + lessons
  pnpm-workspace.yaml  ties fake-site + extension together                       ← substep 1
```

Two toolchains, kept apart: **`uv`** owns `backend/`, **`pnpm` workspace** owns the two
TS packages. They only ever meet over HTTP.

---

## How Step 1 relates to the worksheets

Phase 0 is config, not algorithms — so it leans on almost none of the Python recall the
worksheets drill. That's deliberate: **warm up the environment first, think later.** You've
done `01_comprehensions`; the worksheets that actually *pay off* start at Phase 1 (classes
→ SQLAlchemy models, async → sessions). So during Step 1, if you want a Python rep, keep
going down the worksheet track in parallel — but the build itself here is mostly "type the
config, watch it boot."

---

## The six substeps (each ends in a checkpoint you can SEE)

### Substep 1 — Repo skeleton + pnpm workspace
- **Do:** create the top-level folders above; add `pnpm-workspace.yaml` listing
  `fake-site` and `extension`; a root `.gitignore`.
- **Why:** one repo, two TS packages share one `node_modules` and one install.
- **Skills:** 🔷 monorepo/workspaces, `.gitignore` hygiene.
- **✓ Checkpoint:** `pnpm install` runs at the root without error (even with empty packages).

### Substep 2 — Backend skeleton that serves `/health`
- **Do:** `uv init backend`; add `fastapi` + `uvicorn`; one route `GET /health` → `{"ok": true}`.
- **Why:** proves Python + the web server + your interpreter all work before any DB or logic.
- **Skills:** 🐍 `uv` project, `FastAPI()` app object, a path-operation function, running
  `uvicorn`. (Control-flow basics only — no recall load.)
- **✓ Checkpoint:** `uv run uvicorn app.main:app --reload` → visit `localhost:8000/health`
  → see `{"ok": true}`, and `localhost:8000/docs` shows the auto Swagger UI.

### Substep 3 — Postgres in Docker
- **Do:** `docker-compose.yml` with one `postgres:16` service, a volume, a known
  user/password/db; put the connection URL in `backend/.env`.
- **Why:** a real database, disposable and reproducible — no local install to rot.
- **Skills:** 🐘 Docker service + volume, the `postgresql+asyncpg://user:pass@localhost:5432/db`
  URL shape, `psql` smoke test.
- **✓ Checkpoint:** `docker compose up -d` then
  `docker compose exec db psql -U <user> -d <db> -c '\l'` lists your database.

### Substep 4 — Extension builds and loads (empty)
- **Do:** scaffold `extension/` from the **hnswered substrate** — copy
  [vite.config.ts](vscode://file/Users/adamsohn/Projects/hnswered/vite.config.ts) and its
  `src/{background,sidepanel,shared}` shape; **swap** `@sveltejs/vite-plugin-svelte` →
  `@vitejs/plugin-react`; make `sidepanel.html` mount a one-line React "hello" panel; keep
  `background/index.ts` minimal (just `chrome.sidePanel` open-on-action wiring).
- **Why:** the build pipeline (multi-entry Rollup → flatten html → copy manifest/icons) is
  the fiddliest part of the whole project; get it loading empty now, never fight it later.
- **Skills:** 🧩 MV3 `manifest.json` (`service_worker`, `side_panel`, `action`,
  `permissions`), 🔷 Vite multi-entry build, ⚛️ `createRoot` mount.
- **✓ Checkpoint:** `pnpm --filter extension build` → `chrome://extensions` → Load unpacked
  `extension/dist` → clicking the toolbar icon opens a side panel that says "hello".

### Substep 5 — Fake site dev server
- **Do:** `fake-site/` = a stock React + Vite + TS app; one page that renders a hard-coded
  "Repair Order" heading (no data yet).
- **Why:** this is the Tekmetric stand-in the content script will scrape in Phase 1; we
  just need it serving a page now.
- **Skills:** ⚛️ Vite React entry (`main.tsx`, `createRoot`), a function component, JSX.
- **✓ Checkpoint:** `pnpm --filter fake-site dev` → `localhost:5173` shows the heading.

### Substep 6 — Read the substrate you copied (don't skip)
- **Do:** read [vite.config.ts](vscode://file/Users/adamsohn/Projects/hnswered/vite.config.ts)
  top to bottom and write a 3-line comment in your own `extension/vite.config.ts`
  explaining what `closeBundle` does and why the html gets flattened.
- **Why:** the interview will ask "how does your extension build work?" — you should be
  able to answer from memory, not magic.
- **✓ Checkpoint:** you can say out loud, without looking: *why does a background service
  worker need `type: "module"`, and why is the side panel an HTML entry but the background
  a JS entry?*

---

## Definition of done for Step 1

All six checkpoints pass **independently**:

1. `pnpm install` clean at root
2. `/health` returns JSON + `/docs` renders
3. `psql` lists the database
4. empty React side panel loads in Chrome
5. fake site serves a page
6. you can explain the extension build in your own words

Nothing is connected yet — that's correct. **Phase 1 is the first wire-up** (DB row → API →
fake site → scraped → side panel). Don't start it until the six above are green.

---

## What to watch out for (the rust spots)

- 🐍 forgetting the app is `module:attribute` in the uvicorn target (`app.main:app`).
- 🐘 `localhost` vs the Docker service name — from your host machine it's `localhost:5432`.
- 🧩 the manifest must point at the **flattened** `sidepanel.html` and `background.js`
  paths that the build *emits*, not the `src/` paths.
- 🔷 pnpm `--filter <pkgname>` uses the package's `name` in its `package.json`, not the folder.

---

*Next: the Phase 0 **lesson** (`docs/lessons/00-substrate.md`) — spells out every file in
the "type-it-yourself" format, one substep at a time. Want it whole, or substep-by-substep
as you clear each checkpoint?*
