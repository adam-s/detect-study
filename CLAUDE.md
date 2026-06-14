# detect-study — working agreement

This repo is a **teaching harness**, not a product. It exists to refresh Python,
TypeScript, Chrome extension, Postgres, and React for a coding interview by rebuilding a
Detect-Auto-shaped system from scratch with best-in-class tools.

## How Claude works in this repo
- **Claude implements the code.** Claude writes the application code directly — backend,
  extension, site, tooling — and the docs alongside it. (Earlier this repo ran lesson-first,
  where Claude wrote only `.md` lessons and the human retyped the code; **that mode is
  retired.** No new lessons.)
- **Do not use the memory system.** Anything durable and general goes in this `CLAUDE.md`,
  in `docs/`, in references, or in code comments — not in `~/.claude` memory.
- **Match the surrounding code.** Mirror the existing style, naming, and structure of the
  file/package you're editing (e.g. the TS backend's `.js`-suffixed ESM imports, the Python
  backend's 2-space indent). Typecheck and run the tests after a change.

## The plan
- `docs/plan/00-MASTER-PLAN.md` — stack, phases (vertical-slice), the build map.
- `docs/plan/01-DATA-CONTRACT.md` — the data spine: every table/API derived from what the
  real Detect Auto extension consumes.
- `docs/lessons/` — historical lesson docs from the retired lesson-first mode; kept as
  reference, no longer added to.

## Decisions locked
- Stack: FastAPI + SQLAlchemy 2.0 async + Postgres + Pydantic AI + SSE; React+Vite fake
  site; Chrome extension on the **hnswered Vite/Rollup substrate (not WXT)** with a React
  side panel.
- Best tool, not the company's tool — they want their AI re-architected from scratch.
- Build order: vertical slice first (one car end-to-end, then widen to 5).
- Data model is reverse-engineered from the extension's data intake, not invented.

## Key external references
- Target extension report: `/Users/adamsohn/Projects/detectauto/chrome-extension/docs/REVERSE-ENGINEERING-REPORT.md`
- Sound model entry point: `sound-diagnostics/app/predict.py` (audio → fault JSON)
- Extension substrate to copy: `/Users/adamsohn/Projects/hnswered/vite.config.ts`
- React mental model: https://overreacted.io/a-complete-guide-to-useeffect/
