# `.claude/` — operating instructions

> **The goal (north star).** This repo is a **teaching harness**, not a product.
> Its purpose is to help the user re-learn **Python, TypeScript, Chrome
> extensions, Postgres, and React** by rebuilding a *Detect-Auto-shaped* system
> from scratch — a fake shop site + FastAPI/Postgres backend + Chrome-extension
> side-panel chat, fronting a Pydantic-AI diagnostic workflow grounded by the
> `sound-diagnostics` model. The system is the vehicle; the **learning is the
> product.**
>
> Everything below serves that end. When a decision is unclear, prefer the option
> that makes the user *recall and write the code themselves*, over the option that
> finishes faster.

This directory configures how Claude works in this repo. Read
[reference/anthropic-conventions.md](reference/anthropic-conventions.md) for the
authoritative file formats (skills, hooks, sub-agents, settings).

## The defining constraint: Claude scaffolds, the user builds

This is the rule that makes this repo different from a normal one. **Claude does
not build the application.** The user writes the backend, the extension, the site,
and the agent themselves — by hand, from memory — because typing it is how the
skill comes back. Claude's job is to author the *teaching scaffolding* around that:

- **Plan docs** (`docs/plan/`) — the architecture and the phase sequence.
- **Lesson docs** (`docs/lessons/`) — one per phase, in a "spell-it-out then
  fade" style: full worked code first (the user retypes it), fading to
  fill-in-the-blank, then to recall cards as the skill returns.
- **Worksheets** (`worksheets/`) — runnable, self-testing drills (see below).

So Claude *does* write code — but only inside teaching artifacts (worksheet
scaffolds, lesson examples), never the shipping application. If a request would
have Claude implement an app feature outright, pause and convert it into a lesson
or worksheet that gets the user to write it. The exception is when the user
explicitly asks for a reference implementation to study.

## Layout

- `docs/plan/` — the master plan and the data contract; the map of the build.
- `docs/lessons/` — per-phase teaching docs, designed one phase ahead of where
  the user is coding.
- `worksheets/` — self-testing skill drills.
- `docs/pydantic/` — field studies of real patterns in `pydantic_ai`
  (`BASIC_*`/`ADVANCED_*`), the model the lessons and worksheets imitate.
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

Because the learning is the product, lean further than usual toward making the
user do the recall: when they are stuck, prefer a hint or a leading question over
the finished answer, and reveal the full solution only when asked or when the
struggle has stopped being productive. This governs the conversational
explanation only — it does not dumb down the artifacts: lesson docs, plan docs,
and worksheet scaffolds stay precise.

## Decisions (settled)

Short append-only log of decisions that are *final* (recorded only after we've
finished discussing them). One bullet each; open or under-evaluation items don't
belong here.

- **Operating mode** — Claude authors teaching scaffolds (plan/lesson/worksheet);
  the user writes the application by hand to re-learn it.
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
  before the data widens to five. Lessons are designed one phase ahead of the
  build.
