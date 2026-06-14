# Diagrams — the system at a glance

Visual map of detect-study. Every diagram is **Mermaid** — it renders automatically on
GitHub and in VS Code (install the *Markdown Preview Mermaid Support* extension), so just
open the file.

## Index

| # | Diagram | Type | What it shows |
|---|---------|------|---------------|
| 01 | [Database schema](01-database-er.md) | ER | every Postgres table + how they relate |
| 02 | [Typed contracts](02-typed-contracts.md) | Class | the typed turns the AI emits + the UI renders |
| 03 | [System architecture](03-architecture.md) | Flow | the four layers: front end ↔ backend ↔ AI ↔ data |
| 04 | [Load a repair order](04-seq-load-ro.md) | Sequence | page → scrape → side panel |
| 05 | [Sound → diagnosis](05-seq-sound.md) | Sequence | upload → CLAP model → stored diagnosis |
| 06 | [A chat turn](06-seq-chat-turn.md) | Sequence | **the full path:** panel → graph → Qwen / estimate → SSE → widget |
| 07 | [The chat workflow](07-state-workflow.md) | State | the bounded machine: sound → questions → recommendation |

## The four layers (vocabulary used throughout)

```
 FRONT END            BACKEND (FastAPI)        AI MODELS              DATA
 ─────────            ─────────────────        ─────────              ────
 fake shop site       main.py  (routes)        Qwen 2.5-14B           Postgres
 content script       workflow.py (graph)        (Modal · vLLM)       NAPA JSON + photos
 side panel (chat)    agent / grounding /       predict.py            bundled sound clips
                      maintenance / estimates     (CLAP · CPU)
```

**One sentence:** a fake shop page is *scraped* by the extension, the side panel runs a
*bounded, typed chat workflow* on the backend (a `pydantic-graph`), grounded by a *sound
diagnosis* and *inspection data*, asking *Qwen-generated* questions and ending in a *real
RepairPal estimate* with NAPA part photos.
