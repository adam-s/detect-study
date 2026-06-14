# backend-typescript — the Python backend, ported to TypeScript

This is a **faithful, line-for-line translation** of [`../backend`](../backend) (FastAPI +
SQLAlchemy + Pydantic AI) into a modern TypeScript stack. It runs **side-by-side** with the
Python backend — Python on `:8000`, this one on `:8001` — against the **same Postgres database**,
the **same sound model** (`sound-diagnostics/app/predict.py`), and the **same NAPA/RepairPal
data**. The wire shapes are kept `snake_case`, so the same Chrome-extension side panel works
unchanged against either backend.

## The translation (best-in-class tool ↔ best-in-class tool)

| Concern              | Python (`../backend`)            | TypeScript (here)                          |
| -------------------- | -------------------------------- | ------------------------------------------ |
| HTTP framework       | FastAPI                          | **Hono** (`@hono/node-server`)             |
| ORM                  | SQLAlchemy 2.0 async + asyncpg   | **Drizzle ORM** + `postgres` (postgres.js) |
| Validation / schemas | Pydantic v2                      | **Zod**                                    |
| Agent / LLM          | Pydantic AI                      | **Mastra** `Agent` (`structuredOutput`)    |
| Workflow             | pydantic-graph                   | **Mastra Workflow** (`createWorkflow`)     |
| Streaming            | `StreamingResponse` (SSE)        | `hono/streaming` `streamSSE`               |
| Model endpoint       | OpenAI-compatible → Modal Qwen   | `@ai-sdk/openai` `.chat()` → same Qwen     |
| Tests                | pytest                           | **Vitest**                                 |

The LLM is a Modal-hosted **Qwen2.5-14B** (OpenAI-compatible vLLM). It scales to zero, so the
first chat turn may cold-start for a minute. With no `QWEN_BASE_URL` set, the agent falls back to
canned (but schema-valid) questions, so the demo always runs offline.

## Run it

```bash
nvm use 24                       # node 24.x (24.3 breaks rollup elsewhere; 24.16 is known-good)
cp .env.example .env             # or create .env (see below)
pnpm install
pnpm start                       # serves http://localhost:8001  (pnpm dev = watch mode)
pnpm test                        # vitest — pure logic, no DB/LLM
pnpm typecheck                   # tsc --noEmit
```

`.env` (gitignored):

```
DATABASE_URL=postgresql://detect:detect@localhost:5432/detect
QWEN_BASE_URL=https://adamsohn1--mech-qwen-serve-serve.modal.run/v1
QWEN_API_KEY=modal
PORT=8001
```

The database is **owned and seeded by the Python backend** — both backends read the same tables,
so there is no separate seed here. `pnpm db:pull` introspects the live DB to check the
hand-written `src/schema.ts` against it.

## Map of the code (each file mirrors its `../backend/app/*.py` twin)

| File              | Mirrors             | Does                                                        |
| ----------------- | ------------------- | ---------------------------------------------------------- |
| `src/main.ts`     | `main.py`           | Hono routes + SSE transport + static `/parts` images       |
| `src/schema.ts`   | `models.py`         | Drizzle tables — same names/columns, so it hits same rows  |
| `src/schemas.ts`  | `schemas.py`        | Zod wire shapes (`snake_case`)                             |
| `src/agent.ts`    | `agent.py`          | Mastra agent → typed `Question` (Zod-validated) from Qwen  |
| `src/workflow.ts` | `workflow.py`       | Mastra workflow: `prepare` → branch(ask \| recommend)      |
| `src/grounding.ts`| `grounding.py`      | DB → the agent's grounding (`Deps`)                        |
| `src/maintenance.ts` | `maintenance.py` | pure due/overdue logic + DB loaders                        |
| `src/estimates.ts`| `estimates.py`      | NAPA/RepairPal itemized estimate (reads shared JSON)       |
| `src/diagnose.ts` | `diagnose.py`       | spawns `predict.py` (audio → fault JSON)                   |
| `src/db.ts`       | `db.py`             | postgres.js + Drizzle client + get-or-404                  |
