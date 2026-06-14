# Lesson 06 — The diagnostic workflow as a Pydantic-Graph (Phase 5, backend)

> We rebuild the agent turn into a **bounded, resumable workflow** the idiomatic Pydantic-AI way: a
> **`pydantic-graph`** of typed nodes (`Ask` → `Recommend`), with **server-side state** persisted in a
> `chat_session` row, and `main.py` reduced to **pure SSE transport**. The agent (Pydantic AI) *runs*
> the conversation; the recommendation is **computed** from grounded data. Lesson 07 renders it in a
> professional **assistant-ui** chat.
>
> ```
>  POST /chat/{session_id}/turn {answer?}
>         │
>         ▼   workflow.py (the service — fully testable, no FastAPI)
>   load DiagState from chat_session ─▶ Graph[Ask → Recommend] ─▶ Question | RecommendationCard
>         │                                   │  agent.run()          │  build_recommendation()
>         └──── persist answers back ◀────────┘  (Pydantic AI)        ▼  SSE → assistant-ui
> ```
>
> **HOW TO USE THIS LESSON.** Type each block, read the *why*, run each `✓ CHECKPOINT`. The graph and
> persistence APIs move fast — the **shapes** here are correct; confirm exact call signatures against
> the linked [pydantic-graph docs](https://ai.pydantic.dev/graph/) as you go.
>
> **The pitch:** *"I modeled the workflow as a **typed graph** with **persisted state**, not an
> `if/else` in a route. Each turn is a node; the state survives between turns in `chat_session`, so it's
> resumable and auditable. The LLM runs the dialogue; the recommendation is **computed** from the
> grounded data, so it can't hallucinate a quote."*

---

## Substep 1 — Install the graph + a `chat_session` to persist state

**Why:** the graph's superpower is **resume** — pausing for the human's answer and continuing. Across
stateless HTTP that means **server-side state**, which is the `chat_session` the data contract always
specified. We close that seam now.

```sh
cd backend && uv add pydantic-graph && cd ..
```
> `pydantic-graph` is the standalone graph library Pydantic AI is built on; `pydantic-ai` may already
> pull it in, but add it explicitly so the import is owned.

**The model** → add to [models.py](../../backend/app/models.py):
```python
class ChatSession(Base):
  __tablename__ = "chat_session"
  id: Mapped[int] = mapped_column(primary_key=True)
  repair_order_id: Mapped[int] = mapped_column(ForeignKey("repair_order.id"))
  state: Mapped[dict] = mapped_column(JSON, default=dict)   # the workflow state (answers, …)
```

**The migration** (Alembic owns the schema now — Lesson 04):
```sh
cd backend
uv run alembic revision --autogenerate -m "chat_session"
uv run alembic upgrade head            # read the script first
cd ..
```

**✓ CHECKPOINT:** `uv run alembic current` is at the new head, and `\dt` in `psql` lists `chat_session`.

---

## Substep 2 — The typed turns (the graph's outputs)

**Why:** every turn the workflow can emit is a **typed model**, so the wire and the UI both know its
shape. `Question` already lives in [agent.py](../../backend/app/agent.py); add the **priced
recommendation** as a sibling. No more raw dicts.

**`backend/app/workflow.py`** (new) — start it with the turn types + pricing:
```python
from dataclasses import dataclass, field

from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from .agent import Question, agent
from .grounding import build_deps
from .maintenance import load_recommendations
from .models import RepairOrder


class PricedJob(BaseModel):
  job: str
  reason: str
  severity: str
  price: float


class RecommendationCard(BaseModel):
  summary: str
  jobs: list[PricedJob]
  total: float


PRICING = {"Brake Service": 320.0, "Oil Change": 75.0, "Power Steering": 210.0, "Serpentine Belt": 185.0}
DEFAULT_PRICE = 150.0


async def build_recommendation(session: AsyncSession, repair_order_id: int) -> RecommendationCard:
  """The final turn — COMPUTED from grounded data (sound + inspection + maintenance) + pricing."""
  ro = await session.get(RepairOrder, repair_order_id)
  recs = await load_recommendations(session, ro.vehicle_id)
  jobs = [PricedJob(job=r.job, reason=r.reason, severity=r.severity, price=PRICING.get(r.job, DEFAULT_PRICE))
          for r in recs]
  total = round(sum(j.price for j in jobs), 2)
  lead = jobs[0].job if jobs else "a full inspection"
  return RecommendationCard(
    summary=f"From the sound, the inspection, and the maintenance history, I'd start with {lead}.",
    jobs=jobs, total=total,
  )
```

> The recommendation is a **typed `RecommendationCard`**, assembled from your Phase-4 `load_recommendations`
> + a price table. The LLM never sees it. *Model runs the dialogue, data produces the verdict* — say it.

---

## Substep 3 — The graph: a typed step with `GraphBuilder`

**Why:** the workflow *is* the graph. We use **`GraphBuilder`** — the current (non-deprecated)
pydantic-graph API: typed `state`/`deps`/`output`, async **steps** decorated with `@g.step`, and
**edges** wiring `start → turn → end`. The `turn` step branches to either a `Question` or the priced
`RecommendationCard`. Append to `workflow.py`:

```python
from pydantic_graph import GraphBuilder
from pydantic_graph.step import StepContext

QUESTION_TURNS = 2   # ask this many, then recommend


@dataclass
class WorkflowDeps:
  session: AsyncSession            # steps reach the DB through deps, not globals


@dataclass
class DiagState:
  repair_order_id: int
  answers: list[str] = field(default_factory=list)


_g = GraphBuilder(state_type=DiagState, deps_type=WorkflowDeps, output_type=Question | RecommendationCard)


@_g.step
async def turn(ctx: StepContext[DiagState, WorkflowDeps, None]) -> Question | RecommendationCard:
  """One workflow turn: ask the next question, or — once we have enough answers — recommend."""
  s = ctx.state
  if len(s.answers) >= QUESTION_TURNS:
    return await build_recommendation(ctx.deps.session, s.repair_order_id)    # computed, grounded
  deps = await build_deps(ctx.deps.session, s.repair_order_id)
  prompt = f"TURN {len(s.answers)}. Ask the next question. Prior answers: {s.answers}."
  return (await agent.run(prompt, deps=deps)).output                          # Pydantic AI asks


_g.add(
  _g.edge_from(_g.start_node).to(turn),     # start → turn
  _g.edge_from(turn).to(_g.end_node),       # turn  → end (output = whatever turn returned)
)
workflow = _g.build()
```

> **Why `GraphBuilder`, not `BaseNode`/`Graph`.** v2 of pydantic-graph **deprecated** the
> `BaseNode`-class graph runner (it emits a warning even on the pinned 1.x) in favor of this
> builder: steps are plain async functions, the graph state/deps/output are declared up front, and
> `g.add(...)` wires the edges. A step reaches the DB via **`ctx.deps`** and the conversation via
> **`ctx.state`** — the same dependency-injection discipline as the agent.
>
> Our flow has two *outcomes* but one *decision*, so it's a single `turn` step that branches inside.
> A richer workflow (different question paths, loops) would add more steps and **decision nodes**
> (`g.decision(...)` / `g.match(...)`) — but for a 2-outcome turn, one step is the honest size.
> See the [GraphBuilder docs](https://ai.pydantic.dev/graph/beta/steps/).

---

## Substep 4 — The workflow service: run the graph, persist the state

**Why:** one service owns "given a session and a new answer, produce the next turn" — load state from
`chat_session`, run the graph, save state back. This is where **resume** lives, and it stays
DB-aware-but-web-free (the `grounding.py`/`maintenance.py` rule). Append:

```python
from .models import ChatSession


async def next_turn(session: AsyncSession, session_id: int, answer: str | None) -> Question | RecommendationCard:
  cs = await get_or_404(session, ChatSession, session_id, "chat session")
  answers = list(cs.state.get("answers", []))
  if answer is not None:
    answers.append(answer)

  state = DiagState(repair_order_id=cs.repair_order_id, answers=answers)
  result = await workflow.run(state=state, deps=WorkflowDeps(session))   # builder run: starts at start_node

  cs.state = {"answers": answers}          # persist the conversation back to the row
  await session.commit()
  return result                            # builder run returns the output directly (a Question | RecommendationCard)
```

> **Why this is the resumable design.** The conversation lives in `chat_session.state`, not in the
> client. Reload the page, hit a different server — the next `/turn` picks up exactly where it left
> off. (Going further: `pydantic-graph` ships a `BaseStatePersistence` you can back with this same row
> to snapshot *mid-graph*; we persist the small `DiagState` ourselves, which is plenty for a 2-step
> flow and far clearer to read. See the [persistence docs](https://ai.pydantic.dev/api/pydantic_graph/persistence/).)

**✓ CHECKPOINT (the whole workflow, no web server):**
```sh
cd backend && uv run python -c "
import asyncio
from app.db import SessionLocal
from app.models import ChatSession
from app.workflow import next_turn
async def main():
    async with SessionLocal() as s:
        cs = ChatSession(repair_order_id=1, state={}); s.add(cs); await s.commit()
        print('Q1 :', (await next_turn(s, cs.id, None)))
        print('Q2 :', (await next_turn(s, cs.id, 'braking')))
        print('REC:', (await next_turn(s, cs.id, 'pedal')))
asyncio.run(main())
" && cd ..
```
prints a `Question`, then another `Question`, then a `RecommendationCard` with priced `jobs` + a
`total`. That it runs with **no FastAPI** is the proof the workflow is a real service.

---

## Substep 5 — The route: pure SSE transport (`main.py`)

**Why:** `main.py` now does **nothing but wire** — create a session, then stream whatever turn the
service returns. The state machine is gone from the web layer entirely.

```python
from .schemas import TurnRequest, SessionRequest   # add a couple of tiny wire shapes
from .workflow import next_turn
from .agent import Question
from .models import ChatSession


@app.post("/chat/sessions")
async def create_session(req: SessionRequest, session: AsyncSession = Depends(get_session)):
  cs = ChatSession(repair_order_id=req.repair_order_id, state={})
  session.add(cs); await session.commit()
  return {"session_id": cs.id}


@app.post("/chat/{session_id}/turn")
async def chat_turn(session_id: int, req: TurnRequest, session: AsyncSession = Depends(get_session)):
  turn = await next_turn(session, session_id, req.answer)   # a Question or a RecommendationCard

  async def event_stream():
    text = turn.text if isinstance(turn, Question) else turn.summary
    for word in text.split():
      yield f"data: {json.dumps({'type': 'token', 'text': word + ' '})}\n\n"
      await asyncio.sleep(0.03)
    if isinstance(turn, Question):
      yield f"data: {json.dumps({'type': 'choices', 'choices': [c.model_dump() for c in turn.choices]})}\n\n"
    else:
      yield f"data: {json.dumps({'type': 'recommendation', **turn.model_dump()})}\n\n"
    yield 'data: {"type": "done"}\n\n'

  return StreamingResponse(event_stream(), media_type="text/event-stream")
```

Wire shapes → [schemas.py](../../backend/app/schemas.py):
```python
class SessionRequest(BaseModel):
  repair_order_id: int

class TurnRequest(BaseModel):
  answer: str | None = None       # None starts the session; a choice id advances it
```

> The serialization (`Question`/`RecommendationCard` → SSE frames) is the *one* thing left in the
> route — pure transport. The **`type`** on each frame is what Lesson 07's chat switches its widget
> on. One protocol, two turn shapes.

**✓ CHECKPOINT (HTTP):**
```sh
SID=$(curl -s -X POST localhost:8000/chat/sessions -H 'Content-Type: application/json' -d '{"repair_order_id":1}' | python3 -c "import sys,json;print(json.load(sys.stdin)['session_id'])")
curl -N -s -X POST localhost:8000/chat/$SID/turn -H 'Content-Type: application/json' -d '{}'                  # Q1
curl -N -s -X POST localhost:8000/chat/$SID/turn -H 'Content-Type: application/json' -d '{"answer":"braking"}' # Q2
curl -N -s -X POST localhost:8000/chat/$SID/turn -H 'Content-Type: application/json' -d '{"answer":"pedal"}'   # recommendation
```
The first two stream `token`→`choices`; the third streams `token`→`recommendation`. The backend
workflow is done.

## Recall card / rust spots

- 🐍 the workflow is a **typed graph** (`GraphBuilder`): `@g.step` async functions, edges wired with
  `g.edge_from(start).to(step)` / `.to(end)`, run with `await workflow.run(state=, deps=)` (returns
  the output directly). Use `GraphBuilder`, **not** the deprecated `BaseNode`/`Graph` runner. The
  state machine lives in `workflow.py`, never in the route.
- 🐍 **state is server-side** in `chat_session.state` (JSONB) → resumable + auditable; the route is
  pure SSE transport. The tell: `next_turn` runs in a plain `python -c`.
- 🐍 nodes reach the DB via **`ctx.deps`** and the conversation via **`ctx.state`** — same DI
  discipline as the agent.
- 🐍 the **recommendation is computed**, typed (`RecommendationCard`), from `load_recommendations` +
  `PRICING`. The LLM writes questions, never the quote.
- 🐍 keyless still works: the `FunctionModel` varies on `TURN n` in the prompt; the real model gets
  `Prior answers`.
- 🐢 graph/persistence APIs evolve — the shapes here are right; confirm signatures against the
  [pydantic-graph docs](https://ai.pydantic.dev/graph/).

---

*Next: [07-chat-widgets.md](07-chat-widgets.md) — the panel becomes a **professional assistant-ui
chat**: an external-store runtime fed by this SSE, with **generative-UI components** for the question
chips and the priced recommendation card. That lesson also holds the interview narrative.*
