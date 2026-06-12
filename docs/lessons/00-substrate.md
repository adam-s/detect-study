# Lesson 00 — Substrate (Phase 0), spelled out

> Companion to [02-STEP-1-SUBSTRATE.md](../plan/02-STEP-1-SUBSTRATE.md). That doc is the
> *plan*; this is the *lesson* — every file spelled out with the **why**, in order.
>
> **HOW TO USE THIS LESSON.** Don't copy-paste. **Type every block yourself.** Typing is
> the whole point — it re-fires the motor + recall memory the plan is trying to rebuild.
> Read the *why* first, type the file, run the checkpoint, then move on. Each substep ends
> in a `✓ CHECKPOINT` you can see with your own eyes before continuing.
>
> Run everything from the repo root unless a step says otherwise:
> `cd /Users/adamsohn/Projects/detect-study`

---

## Substep 1 — Repo skeleton + pnpm workspace

**Why:** one repo, two TypeScript packages (`fake-site`, `extension`) sharing one install.
`pnpm` "workspaces" means one `pnpm install` at the root wires them both up.

Make the folders:
```sh
mkdir -p backend fake-site extension docs/lessons
```

**`pnpm-workspace.yaml`** (repo root) — tells pnpm which folders are packages:
```yaml
packages:
  - "fake-site"
  - "extension"
```

**`package.json`** (repo root) — the workspace root; `private` so it's never published:
```json
{
  "name": "detect-study",
  "private": true,
  "version": "0.0.0"
}
```

**`.gitignore`** (repo root) — keep build junk and secrets out of git:
```gitignore
node_modules/
dist/
.venv/
__pycache__/
*.pyc
*.egg-info/
.env
backend/.env
.pytest_cache/
```

> `pnpm install` will warn that the package folders are empty until Substep 4/5 add their
> `package.json`s — that's fine. Re-run it after those.

**✓ CHECKPOINT:** `pnpm install` runs at the root without an error.

---

## Substep 2 — Backend that serves `/health`

**Why:** prove Python + the web server + your interpreter all work *before* any database or
logic. `uv` is the modern Python project manager (venv + deps + runner in one).

Create the project and add the two deps:
```sh
uv init backend
cd backend
uv add fastapi "uvicorn[standard]"
cd ..
```
`uv init` made a sample `hello.py` — ignore/delete it; we use an `app/` package instead.

**`backend/app/__init__.py`** — empty file; it makes `app/` an importable package:
```python
```
(yes, literally empty — just create it.)

**`backend/app/main.py`** — the entire backend, for now:
```python
from fastapi import FastAPI

# The ASGI application object. uvicorn looks for this by name.
app = FastAPI(title="detect-study backend")


@app.get("/health")
def health() -> dict[str, bool]:
    # A liveness probe: if this returns, the server is up.
    return {"ok": True}
```

Line-by-line:
- `app = FastAPI(...)` — the single application object the server runs.
- `@app.get("/health")` — registers the function below as the handler for `GET /health`.
- the return dict is auto-serialized to JSON; the `-> dict[str, bool]` type hint also feeds
  the auto-generated API docs.

Run it (from `backend/`):
```sh
cd backend
uv run uvicorn app.main:app --reload
```
`app.main:app` = "in module `app.main`, the object named `app`." (This `module:attribute`
shape is the #1 thing people fumble — burn it in.)

**✓ CHECKPOINT:** open `http://localhost:8000/health` → `{"ok":true}`, and
`http://localhost:8000/docs` → interactive Swagger UI listing your route. Leave it running
or `Ctrl-C`; come back to it in Phase 1.

---

## Substep 3 — Postgres in Docker

**Why:** a real database, disposable and reproducible — nothing to install on your Mac that
can rot. One `docker-compose.yml`, one command.

**`docker-compose.yml`** (repo root):
```yaml
services:
  db:
    image: postgres:16
    environment:
      POSTGRES_USER: detect
      POSTGRES_PASSWORD: detect
      POSTGRES_DB: detect
    ports:
      - "5432:5432"          # host:container — reach it at localhost:5432
    volumes:
      - pgdata:/var/lib/postgresql/data   # data survives `down`/`up`

volumes:
  pgdata:
```

**`backend/.env`** — the connection string your backend will read in Phase 1:
```dotenv
DATABASE_URL=postgresql+asyncpg://detect:detect@localhost:5432/detect
```
Read the URL shape: `driver://user:password@host:port/dbname`. `+asyncpg` picks the async
driver SQLAlchemy will use. From your **host machine** the host is `localhost` (the `ports:`
mapping exposes it); only *inside* the compose network would it be `db`.

Start it:
```sh
docker compose up -d
```

**✓ CHECKPOINT:**
```sh
docker compose exec db psql -U detect -d detect -c '\l'
```
lists your `detect` database. (`\l` = list databases.)

---

## Substep 4 — Extension builds and loads (empty)

**Why:** the build pipeline (multi-entry Rollup → flatten the panel HTML → copy the
manifest) is the fiddliest part of the whole project. Get it loading an empty React panel
*now* so you never fight it once real code is on top. This is the **hnswered substrate**,
with the one swap: Svelte → React.

**`extension/package.json`:**
```json
{
  "name": "extension",
  "private": true,
  "version": "0.0.0",
  "type": "module",
  "scripts": {
    "build": "vite build",
    "dev": "vite build --watch --mode development"
  },
  "dependencies": {
    "react": "^18.3.1",
    "react-dom": "^18.3.1"
  },
  "devDependencies": {
    "@types/chrome": "^0.0.287",
    "@types/react": "^18.3.0",
    "@types/react-dom": "^18.3.0",
    "@vitejs/plugin-react": "^4.3.0",
    "typescript": "^5.7.0",
    "vite": "^6.0.0"
  }
}
```

**`extension/vite.config.ts`** — copied from
[hnswered](vscode://file/Users/adamsohn/Projects/hnswered/vite.config.ts), Svelte plugin
swapped for React, icon copy made optional:
```ts
import { defineConfig } from 'vite';
import react from '@vitejs/plugin-react';
import { resolve, dirname } from 'node:path';
import { fileURLToPath } from 'node:url';
import { cpSync, existsSync, renameSync, rmSync } from 'node:fs';

const __dirname = dirname(fileURLToPath(import.meta.url));

export default defineConfig({
  plugins: [
    react(),
    {
      name: 'extension-bundle',
      // closeBundle runs AFTER Vite finishes writing dist/. We use it to lay the
      // files out the way Chrome's MV3 loader expects them.
      closeBundle() {
        // 1. manifest must sit at dist/ root, next to background.js
        cpSync(resolve(__dirname, 'manifest.json'), resolve(__dirname, 'dist/manifest.json'));
        // 2. icons are optional in Phase 0 — copy only if the folder exists
        const icons = resolve(__dirname, 'icons');
        if (existsSync(icons)) cpSync(icons, resolve(__dirname, 'dist/icons'), { recursive: true });
        // 3. Vite emits the panel at dist/src/sidepanel/sidepanel.html; flatten it
        //    to dist/sidepanel.html so the manifest's default_path resolves.
        const nested = resolve(__dirname, 'dist/src/sidepanel/sidepanel.html');
        const flat = resolve(__dirname, 'dist/sidepanel.html');
        if (existsSync(nested)) renameSync(nested, flat);
        const staleSrc = resolve(__dirname, 'dist/src');
        if (existsSync(staleSrc)) rmSync(staleSrc, { recursive: true, force: true });
      },
    },
  ],
  build: {
    outDir: 'dist',
    emptyOutDir: true,
    modulePreload: { polyfill: false },
    rollupOptions: {
      input: {
        // TWO entry points, two different shapes:
        background: resolve(__dirname, 'src/background/index.ts'),     // a JS file
        sidepanel: resolve(__dirname, 'src/sidepanel/sidepanel.html'), // an HTML page
      },
      output: {
        // background must be a single, predictably-named file the manifest points at
        entryFileNames: (chunk) => (chunk.name === 'background' ? 'background.js' : 'assets/[name]-[hash].js'),
        chunkFileNames: 'assets/[name]-[hash].js',
        assetFileNames: 'assets/[name]-[hash][extname]',
        format: 'es',
      },
      preserveEntrySignatures: 'strict',
    },
    target: 'esnext',
    minify: false, // readable output while you learn; flip to true for a "real" build
  },
});
```

**`extension/manifest.json`** — the MV3 declaration:
```json
{
  "manifest_version": 3,
  "name": "Detect Study",
  "version": "0.0.1",
  "description": "Study harness side panel.",
  "permissions": ["sidePanel", "storage"],
  "background": {
    "service_worker": "background.js",
    "type": "module"
  },
  "action": {
    "default_title": "Detect Study"
  },
  "side_panel": {
    "default_path": "sidepanel.html"
  }
}
```
Note the manifest points at the **built, flattened** paths (`background.js`,
`sidepanel.html`) — the ones `closeBundle` produced, *not* the `src/` paths.

**`extension/src/background/index.ts`** — the service worker; its only Phase-0 job is to
open the panel when you click the toolbar icon:
```ts
// On install, tell Chrome to open the side panel whenever the toolbar action is clicked.
chrome.runtime.onInstalled.addListener(() => {
  chrome.sidePanel.setPanelBehavior({ openPanelOnActionClick: true });
});
```

**`extension/src/sidepanel/sidepanel.html`** — the panel is a real web page; this is its
HTML entry (Vite finds the `<script>`, bundles it, emits hashed assets):
```html
<!doctype html>
<html>
  <head>
    <meta charset="utf-8" />
    <title>Detect Study</title>
  </head>
  <body>
    <div id="root"></div>
    <script type="module" src="./main.tsx"></script>
  </body>
</html>
```

**`extension/src/sidepanel/main.tsx`** — mount React into `#root`:
```tsx
import { createRoot } from 'react-dom/client';
import { App } from './App';

createRoot(document.getElementById('root')!).render(<App />);
```

**`extension/src/sidepanel/App.tsx`** — the whole UI, for now:
```tsx
export function App() {
  return <h1>hello from the side panel</h1>;
}
```

**`extension/tsconfig.json`:**
```json
{
  "compilerOptions": {
    "target": "ESNext",
    "module": "ESNext",
    "moduleResolution": "bundler",
    "jsx": "react-jsx",
    "strict": true,
    "lib": ["ESNext", "DOM", "DOM.Iterable"],
    "types": ["chrome"],
    "skipLibCheck": true,
    "noEmit": true
  },
  "include": ["src"]
}
```

Install the new deps and build:
```sh
pnpm install
pnpm --filter extension build
```

Load it: Chrome → `chrome://extensions` → toggle **Developer mode** → **Load unpacked** →
pick `extension/dist`. Pin the extension, click its icon.

**✓ CHECKPOINT:** a side panel opens reading **"hello from the side panel."**

---

## Substep 5 — Fake site dev server

**Why:** this React app is the Tekmetric/Shop-Ware stand-in the content script will scrape
in Phase 1. For now it just needs to serve a page.

**`fake-site/package.json`:**
```json
{
  "name": "fake-site",
  "private": true,
  "version": "0.0.0",
  "type": "module",
  "scripts": {
    "dev": "vite",
    "build": "vite build",
    "preview": "vite preview"
  },
  "dependencies": {
    "react": "^18.3.1",
    "react-dom": "^18.3.1"
  },
  "devDependencies": {
    "@types/react": "^18.3.0",
    "@types/react-dom": "^18.3.0",
    "@vitejs/plugin-react": "^4.3.0",
    "typescript": "^5.7.0",
    "vite": "^6.0.0"
  }
}
```

**`fake-site/vite.config.ts`:**
```ts
import { defineConfig } from 'vite';
import react from '@vitejs/plugin-react';

export default defineConfig({ plugins: [react()] });
```

**`fake-site/index.html`** (Vite's default entry lives at the package root):
```html
<!doctype html>
<html>
  <head>
    <meta charset="utf-8" />
    <title>Shop Manager (fake)</title>
  </head>
  <body>
    <div id="root"></div>
    <script type="module" src="/src/main.tsx"></script>
  </body>
</html>
```

**`fake-site/src/main.tsx`:**
```tsx
import { createRoot } from 'react-dom/client';
import { App } from './App';

createRoot(document.getElementById('root')!).render(<App />);
```

**`fake-site/src/App.tsx`:**
```tsx
export function App() {
  return <h1>Repair Order</h1>;
}
```

**`fake-site/tsconfig.json`** (same as the extension's, minus the chrome types):
```json
{
  "compilerOptions": {
    "target": "ESNext",
    "module": "ESNext",
    "moduleResolution": "bundler",
    "jsx": "react-jsx",
    "strict": true,
    "lib": ["ESNext", "DOM", "DOM.Iterable"],
    "skipLibCheck": true,
    "noEmit": true
  },
  "include": ["src"]
}
```

Install and run:
```sh
pnpm install
pnpm --filter fake-site dev
```

**✓ CHECKPOINT:** `http://localhost:5173` shows **"Repair Order."**

---

## Substep 6 — Understand what you copied

**Why:** the interview *will* ask "how does your extension build work?" Answer from
understanding, not magic.

Add this comment to the top of your `extension/vite.config.ts`, **in your own words**:
```ts
// This config emits an MV3 extension from two entries:
//  - background (a TS file → one background.js) : Chrome runs it headless, no DOM,
//    declared `type: "module"` so it can use ESM `import`s.
//  - sidepanel  (an HTML page → bundled assets) : the panel is a real rendered web
//    page, so its entry is HTML that Vite processes.
// closeBundle() then lays files out for Chrome: manifest at the root, panel HTML
// flattened to dist/sidepanel.html so manifest `default_path` resolves.
```

**✓ CHECKPOINT (out loud, no notes):**
- Why is the background a JS entry but the side panel an HTML entry?
- Why does the service worker need `"type": "module"`?
- What does `closeBundle` move, and why would the panel break without the flatten step?

---

## Step 1 is done when…

All six checkpoints are green:
1. `pnpm install` clean · 2. `/health` + `/docs` · 3. `psql` lists the db ·
4. empty React panel loads · 5. fake site serves a page · 6. you can explain the build.

Nothing is wired together yet — correct. **Phase 1 makes the first connection:** a real
`vehicle`/`repair_order`/`inspection` row in Postgres → a FastAPI endpoint → rendered on
the fake site → scraped by the content script → shown in the side panel. Tell me when the
board is green and I'll write Lesson 01.
