# detect-study — working agreement

This repo is a **teaching harness**, not a product. It exists to refresh Python,
TypeScript, Chrome extension, Postgres, and React for a coding interview by rebuilding a
Detect-Auto-shaped system from scratch with best-in-class tools.

## How Claude works in this repo
- **Claude writes only `.md` files** — planning docs and lesson docs. **Never app code.**
  The human writes all the actual code, from the lessons, to re-learn it.
- **Do not use the memory system.** Anything durable and general goes in this `CLAUDE.md`,
  in `docs/`, in references, or in code comments — not in `~/.claude` memory.
- **Lessons are designed one phase ahead** of where the human is coding, never all upfront.

## Lesson pedagogy (important)
The human is rusty ("I don't remember anything"). Lessons **spell out the full code first**
so it can be retyped to re-fire recall, then **fade**: full worked example → fill-in-the-
blank skeleton → terse recall card. Mirror the style of
`docs/pydantic/{BASIC,ADVANCED}_PYTHON_PATTERNS.md` — interview-form snippets + real
`file:line` references into the codebases.

## The plan
- `docs/plan/00-MASTER-PLAN.md` — stack, phases (vertical-slice), per-phase skills to recall.
- `docs/plan/01-DATA-CONTRACT.md` — the data spine: every table/API derived from what the
  real Detect Auto extension consumes.
- `docs/lessons/` — per-phase lesson docs (written as we go).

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
