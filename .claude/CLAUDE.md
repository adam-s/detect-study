# `.claude/` — operating instructions

> **The goal (north star).** This repo is a personal rebuild of a
> *Detect-Auto-shaped* system from scratch with best-in-class tools — a fake shop
> site + FastAPI/Postgres backend (and a TypeScript port) + Chrome-extension
> side-panel chat, fronting a Pydantic-AI diagnostic workflow grounded by the
> `sound-diagnostics` model. It doubles as a study repo for refreshing **Python,
> TypeScript, Chrome extensions, Postgres, and React**, but the deliverable is a
> working system.
>
> Everything below serves that end. When a decision is unclear, prefer the option
> that keeps the system correct, simple, and consistent with the code already here.

This directory configures how Claude works in this repo. Read
[reference/anthropic-conventions.md](reference/anthropic-conventions.md) for the
authoritative file formats (skills, hooks, sub-agents, settings).

## Operating mode: Claude implements the code

Claude writes the application code directly — backend, extension, site, tooling —
plus the docs that describe it. **The earlier lesson-first mode is retired:** the
repo no longer runs on `.md` lessons that the user retypes by hand, and **no new
lessons are written.** When implementing:

- **Match the surrounding code** — the style, naming, and structure of the
  file/package you're editing. Verify with the package's typecheck/tests.
- **Plan docs** (`docs/plan/`) still hold the architecture and the build map; keep
  them current as the system changes.
- **`docs/lessons/`** are historical artifacts from the retired mode — reference
  only, not added to.
- **Worksheets** (`worksheets/`) remain valid as optional self-testing drills (see
  below); they are independent of the retired lesson mode.

## Layout

- `docs/plan/` — the master plan and the data contract; the map of the build.
- `docs/lessons/` — historical per-phase teaching docs from the retired
  lesson-first mode; reference only, not added to.
- `worksheets/` — self-testing skill drills.
- `docs/pydantic/` — field studies of real patterns in `pydantic_ai`
  (`BASIC_*`/`ADVANCED_*`), which the worksheets imitate.
- `reference/` — distilled docs and standards, lazy-loaded when relevant.
- `sound-diagnostics/` — the existing audio→fault model the backend wraps;
  treat it as a dependency to integrate, not code to rebuild.

## How worksheets work

A worksheet is a single runnable file that drills one skill cluster. It is the
fastest way the user warms up cold memory, so it follows a fixed contract:

- **One blank per exercise.** Each exercise leaves exactly one token — `____` —
  for the user to fill. Vary which part is blanked (the map expression, the
  predicate, sometimes the whole expression) to match the difficulty the skill
  deserves.
- **Always runs; never crashes on a blank.** An unfilled `____` is reported as
  `TODO`, a correct fill as `PASS`, a wrong fill as `FAIL` with the diff. The
  file is a live scoreboard the user re-runs after each fill; it exits non-zero
  until the whole board is green.
- **Each exercise carries a GOAL, a HINT, and a real source reference.** The GOAL
  states the result, the HINT recalls the shape without giving the literal
  answer, and the reference points at where this exact pattern lives in real code
  (e.g. the `pydantic_ai` source) so the user can read the grown-up version after
  writing the toy one.
- **Self-contained and dependency-light** where possible, so a worksheet runs
  with nothing installed, and instructions for running it live at the top of the
  file.
- **Organized to mirror the pattern studies.** Worksheet topics track the
  sections of the `docs/pydantic/` field studies, so the drills and the
  reference reinforce each other.

When asked for a "next" worksheet, generalize from this contract — do not copy a
previous file's specific exercises.

## Core principle: keep instructions general, never specific

Every instruction in `.claude/` — this file, agents, skills, hooks, reference
docs — must be written to **generalize**. State the principle, the heuristic, or
the standard. Do not hard-code the particulars of one module, file, function, or
task.

Specifics rot. File paths get renamed, functions get refactored, a list of "the
five things to check" goes stale the moment a sixth is added. An instruction
pinned to today's code is wrong tomorrow and quietly misleads. A generalized
instruction stays true and lets Claude discover the current specifics by reading
the code.

**An example may support a generalized instruction — but never replace it.** Lead
with the general rule; offer a concrete case only to illustrate it, and mark it as
illustrative. The rule must still hold if the example is deleted.

- ✅ "A worksheet exercise blanks exactly one token and always reports a
  pass/todo/fail state." *(principle — survives new worksheets)*
- ✅ The same, then: "e.g. worksheet 01 blanks the map expression in a list
  comprehension." *(example earns its place by clarifying the rule)*
- ❌ "In `01_comprehensions.py`, ex01 blanks `[n*n for n in nums]` and the
  scoreboard lives at line 230." *(specifics — pin the instruction to code that
  will move, and go stale on the next edit)*

When you find yourself writing a file path, a symbol name, or an enumerated
checklist of project details, stop and ask what general rule it is an instance
of. Write that rule instead. If a specific genuinely must be named (a run
command, an external URL), isolate it so the surrounding guidance stays general.

## Explaining to the user — plain language, and the learning comes first

When **explaining a concept, result, or finding to the user**, write so a sharp
12-year-old could follow: lead with an everyday analogy, prefer short concrete
sentences, and either avoid jargon or define it in passing. Explain *why it
matters*, not just what happened.

This plain-language guidance governs the conversational explanation only — it does
not dumb down the artifacts: code, plan docs, and worksheet scaffolds stay precise.

## Decisions (settled)

Short append-only log of decisions that are *final* (recorded only after we've
finished discussing them). One bullet each; open or under-evaluation items don't
belong here.

- **Operating mode** — Claude implements the application code directly (backend,
  extension, site, tooling) plus its docs. The earlier lesson-first mode, where
  Claude wrote only `.md` lessons and the user retyped the code, is **retired**;
  no new lessons.
- **Stack — best tool, not the incumbent's tool.** The target company was unhappy
  with their existing AI and wants it re-architected; so we choose best-in-class
  (FastAPI + async SQLAlchemy 2.0 + Postgres + Pydantic AI + SSE; React/Vite
  front ends), not whatever the shipped extension used.
- **Extension substrate** — the existing `hnswered` Vite/Rollup MV3 substrate
  (multi-entry background + side panel, manifest copied at bundle close), with a
  React side panel and an added content script. Not WXT.
- **Data is the spine** — every table and endpoint is modeled on the data that
  flows into the real Detect Auto extension; the schema is reconstructed from that
  contract, not invented.
- **Iteration** — vertical slice first: one car walks the entire path end-to-end
  before the data widens to five.
