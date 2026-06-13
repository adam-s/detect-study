# Lesson 03 — The agent's first turn (Phase 3), spelled out

> The centerpiece. A **Pydantic AI agent**, grounded by the Civic's sound diagnosis + its
> red inspection items, produces a **typed multiple-choice question**, and the backend
> **streams it over SSE** into the side panel — which renders it "typing" and shows
> clickable choices. This is where the async-generator / `for await` skills from worksheets
> 04a/04b/04d become a real feature.
>
> ```
> red items + diagnosis ──▶ Pydantic AI agent ──▶ typed Question{text, choices}
>   (from Postgres)              (grounded)               │  SSE stream
>                                                         ▼
>                          panel "types" the question, shows 3 choice buttons
> ```
>
> **HOW TO USE THIS LESSON.** Type every block, read the *why*, run each `✓ CHECKPOINT`.
>
> **The architecture pitch (say this in the interview):** the agent does **not** free-associate.
> It receives *grounded structured inputs* (the audio fault + the red findings) and returns a
> *typed, validated* `Question` — a bounded workflow turn, not an open chatbot. That typed,
> grounded design is the whole point.
>
> **Keyless by default:** with no `QWEN_BASE_URL` set, the agent runs on a `FunctionModel`
> stand-in (like the sound-diagnosis canned fallback) so the demo always works. Point it at
> your **Modal-hosted Qwen2.5-14B** endpoint (Substep 1b) to get a *real* grounded question
> on your own serverless GPU — no external API key, and it scales to zero when idle.

---

## Substep 1 — The agent (typed output, grounded by deps)

**Why:** define the agent once — its typed output (`Question`), its runtime dependencies
(`Deps`), and a dynamic system prompt that injects the grounded context.

Install it (from `backend/`):
```sh
cd backend && uv add "pydantic-ai-slim[openai]" && cd ..
```
> `pydantic-ai-slim` is the core; the `[openai]` extra adds the **OpenAI-compatible**
> provider — which is how we talk to the Modal vLLM endpoint (vLLM speaks the OpenAI API).
> The keyless `FunctionModel`/`TestModel` live in the core, so the demo runs without the
> extra even — the real model is a one-env-var flip away.

**`backend/app/agent.py`:**
```python
import json
import os
from dataclasses import dataclass

from pydantic import BaseModel
from pydantic_ai import Agent, RunContext
from pydantic_ai.messages import ModelMessage, ModelResponse, ToolCallPart
from pydantic_ai.models.function import AgentInfo, FunctionModel
from pydantic_ai.models.openai import OpenAIChatModel
from pydantic_ai.providers.openai import OpenAIProvider


# ---- the agent's TYPED output (this is the contract the UI renders) ----
class Choice(BaseModel):
    id: str
    label: str


class Question(BaseModel):
    text: str
    choices: list[Choice]


# ---- the runtime DEPENDENCIES the agent is grounded on ----
# These mirror EXACTLY what Phase 2's sound model emits (see backend/app/diagnose.py:
# fault_probability, verdict, top_causes) — the agent is grounded on real data, not
# invented fields. Keep this dataclass in lock-step with the Diagnosis model.
@dataclass
class Deps:
    concern: str
    verdict: str             # the sound model's call, e.g. 'likely fault'
    fault_probability: float # 0.0–1.0 — how sure the model is something's wrong
    top_cause: str           # most-likely area from top_causes[0]['part'], e.g. 'brakes'
    red_items: list[str]     # names of red inspection items


# ---- keyless stand-in: returns a valid Question with NO LLM call ----
def _canned(messages: list[ModelMessage], info: AgentInfo) -> ModelResponse:
    q = {
        "text": "When does the noise happen?",
        "choices": [
            {"id": "a", "label": "Only while braking"},
            {"id": "b", "label": "On cold start, then fades"},
            {"id": "c", "label": "Constantly, rising with engine RPM"},
        ],
    }
    # structured output is collected via a tool call — answer that tool directly
    return ModelResponse(parts=[ToolCallPart(info.output_tools[0].name, json.dumps(q))])


# real model = your Modal-hosted Qwen2.5-14B (OpenAI-compatible); else the keyless stand-in.
# QWEN_BASE_URL is the Modal endpoint URL + /v1 (see Substep 1b).
_QWEN_URL = os.getenv("QWEN_BASE_URL")
if _QWEN_URL:
    _MODEL = OpenAIChatModel(
        "Qwen/Qwen2.5-14B-Instruct",
        provider=OpenAIProvider(base_url=_QWEN_URL, api_key=os.getenv("QWEN_API_KEY", "modal")),
    )
else:
    _MODEL = FunctionModel(_canned)

agent = Agent(_MODEL, output_type=Question, deps_type=Deps)


@agent.system_prompt
def grounding(ctx: RunContext[Deps]) -> str:
    reds = ", ".join(ctx.deps.red_items) or "none"
    return (
        "You are a master auto-mechanic's assistant. Ask the SINGLE best multiple-choice "
        "question that would most narrow down the true cause — do not diagnose yet.\n"
        f"Customer concern: {ctx.deps.concern!r}.\n"
        # the sound model gives a verdict + a probability + a most-likely area — not the exact part:
        f"Sound model: verdict {ctx.deps.verdict!r}, fault probability "
        f"{ctx.deps.fault_probability:.0%}, most-likely area: {ctx.deps.top_cause} "
        "(it cannot name the exact part from audio — narrow that with the question).\n"
        f"Red inspection findings: {reds}.\n"
        "Give 3–4 concrete choices, each phrased as something the mechanic would observe, "
        "with a short id (a, b, c) and a label."
    )
```

Read the shape: `output_type=Question` makes Pydantic AI *force* the model to return data
matching `Question` (validated for you). `deps_type=Deps` + the `@agent.system_prompt`
reading `ctx.deps` is how the question gets **grounded** in the real RO data.

**✓ CHECKPOINT (keyless):**
```sh
cd backend && uv run python -c "
import asyncio
from app.agent import agent, Deps
d = Deps(concern='grinding when braking', verdict='likely fault',
         fault_probability=0.82, top_cause='brakes', red_items=['Front brake pads'])
print(asyncio.run(agent.run('Ask the next question.', deps=d)).output)
" && cd ..
```
prints a `Question(text=..., choices=[Choice(...), ...])`.

---

## Substep 1b — (the real LLM) deploy Qwen2.5-14B on Modal

> ⚠️ **This is the one piece not yet smoke-tested live** — vLLM flags + Modal's web-server
> decorator are easy to get subtly wrong. Deploy it once and confirm `/v1/models` responds
> before relying on it. (Ping me and I'll deploy + verify it with you.) The keyless path
> above already makes the whole lesson runnable, so this is an upgrade, not a blocker.

**Why:** a real, grounded question — on your **own** serverless GPU, using your Modal
credits, no external API key. It **scales to zero** when idle. The Qwen2.5-14B weights are
already cached in the `huggingface-cache` Modal Volume (your batch `modal_qwen.py` put them
there), so this serve version reuses them.

**`sound-diagnostics/modal/serve_qwen.py`** — a live vLLM OpenAI-compatible endpoint:
```python
"""Live vLLM OpenAI-compatible endpoint for Qwen2.5-14B on Modal.
Reuses the huggingface-cache Volume (weights already cached by modal_qwen.py).

  uv run --with modal modal deploy modal/serve_qwen.py
  -> prints a URL like https://<you>--mech-qwen-serve-serve.modal.run
     the OpenAI base is that URL + /v1
"""
import subprocess

import modal

MODEL = "Qwen/Qwen2.5-14B-Instruct"

vllm_image = (
    modal.Image.from_registry("nvidia/cuda:12.8.1-devel-ubuntu22.04", add_python="3.12")
    .entrypoint([])  # clear the CUDA base image's entrypoint (Modal's vLLM serving pattern)
    .uv_pip_install("vllm==0.11.0", "transformers==4.57.0", "huggingface_hub[hf_transfer]")
    .env({"HF_HUB_ENABLE_HF_TRANSFER": "1"})
)
hf_cache = modal.Volume.from_name("huggingface-cache", create_if_missing=True)
app = modal.App("mech-qwen-serve")


@app.function(
    image=vllm_image,
    gpu="L40S",                 # 48GB fits 14B natively; ~$1.95/hr while running
    timeout=20 * 60,
    scaledown_window=120,       # stay warm 2 min after the last request, then → $0
    max_containers=1,
    volumes={"/root/.cache/huggingface": hf_cache},
)
@modal.concurrent(max_inputs=8)
@modal.web_server(port=8000, startup_timeout=10 * 60)
def serve():
    # tool-calling MUST be on — Pydantic AI's structured output rides on tool calls
    subprocess.Popen(
        f"vllm serve {MODEL} --host 0.0.0.0 --port 8000 --max-model-len 8192 "
        "--enable-auto-tool-choice --tool-call-parser hermes",
        shell=True,
    )
```

Deploy it (your `~/.modal.toml` token is picked up automatically):
```sh
cd sound-diagnostics
uv run --with modal modal deploy modal/serve_qwen.py   # prints the endpoint URL
cd ..
```

Wire the backend to it — append the URL (with `/v1`) to `backend/.env`:
```dotenv
QWEN_BASE_URL=https://<you>--mech-qwen-serve-serve.modal.run/v1
```

**✓ CHECKPOINT:** the endpoint lists the model (first hit cold-starts ~1–2 min while it
loads weights + boots vLLM):
```sh
curl -s https://<you>--mech-qwen-serve-serve.modal.run/v1/models | python3 -m json.tool
```
shows `Qwen/Qwen2.5-14B-Instruct`. Re-run the Substep-1 keyless checkpoint with
`QWEN_BASE_URL` now set and you get a *real* generated `Question`.

> **For the live interview:** set `min_containers=1` (or hit the endpoint once) a few minutes
> before, so the first "Ask" is instant instead of cold-starting. Flip it back to `0`
> after, so it scales to zero and stops billing.

---

## Substep 2 — Stream the turn over SSE

**Why:** the panel should see the question arrive incrementally. A route loads the grounded
context from Postgres, runs the agent, then **yields SSE frames** — the async generator you
drilled in worksheet 04a, served by `StreamingResponse`.

**The placement rule (do this part right — it's the real lesson).** `main.py` is your **web
layer**: routes and wiring, nothing else. Everything a route *uses* lives in its own module
and gets imported — exactly the pattern you already set in Phase 1/2 (`schemas.py` holds wire
shapes; `diagnose.py` holds a service). So Substep 2 is **three files**, not one paste:

| Piece | Goes in | Because it's… |
| --- | --- | --- |
| `TurnRequest` | `schemas.py` | a wire shape, like every other `*Out` |
| `build_deps` | **`grounding.py`** (new) | a service: DB → `Deps` |
| `/chat/turn` route + `event_stream` | `main.py` | web wiring |

Work the three steps in order.

### 2a — the request shape → `backend/app/schemas.py`

The body the panel POSTs is `{"repair_order_id": 1}`. That's an *input* wire shape, so it
belongs beside your `*Out` models. `schemas.py` already imports `BaseModel`, so just add:

```python
class TurnRequest(BaseModel):   # plain BaseModel — JSON coming IN, so NOT _Orm/from_attributes
    repair_order_id: int
```
> Your `*Out` models inherit `_Orm` so Pydantic can read attributes off a SQLAlchemy object
> (`ro.vehicle.year`). `TurnRequest` is the opposite direction — raw JSON *in* — so it's a
> plain `BaseModel`. Same module, different base, because input ≠ output.

### 2b — the grounding loader → new file `backend/app/grounding.py`

This is the service that goes to the data and comes back with a `Deps`. Because it lives in
its own module now, it carries **its own imports** — it can't borrow `main.py`'s. That's the
whole point: it no longer depends on the web layer to run, so you (and your tests) can call
`build_deps(session, 1)` standalone.

```python
from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from .agent import Deps
from .models import Diagnosis, Inspection, InspectionItem, RepairOrder


async def build_deps(session: AsyncSession, ro_id: int) -> Deps:
    """Load the RO + its latest diagnosis + red findings, and assemble the agent's grounding."""
    ro = await session.get(RepairOrder, ro_id)
    if ro is None:
        raise HTTPException(status_code=404, detail="repair order not found")
    # latest diagnosis for this RO (if any)
    diag = (
        await session.execute(
            select(Diagnosis).where(Diagnosis.repair_order_id == ro_id).order_by(Diagnosis.id.desc())
        )
    ).scalars().first()
    # red inspection items (names only)
    red = (
        await session.execute(
            select(InspectionItem.name)
            .join(Inspection)
            .where(Inspection.repair_order_id == ro_id, InspectionItem.severity == "red")
        )
    ).scalars().all()
    return Deps(
        concern=ro.customer_concern,
        # pull straight from the Phase-2 Diagnosis row; sane defaults if no sound clip yet
        verdict=diag.verdict if diag else "no sound analysis yet",
        fault_probability=diag.fault_probability if diag else 0.0,
        top_cause=(diag.top_causes[0]["part"] if diag and diag.top_causes else "unknown"),
        red_items=list(red),
    )
```
> Note `build_deps` imports `Deps` from `agent.py` — **one direction only**. `agent.py` stays
> pure (no DB, no ORM); `grounding.py` is allowed to know about both the agent's `Deps` type
> *and* the database, because its whole job is to bridge them. Keep the arrow pointing this
> way and the agent never gets welded to your tables.
>
> *(Purist aside, not required here: raising `HTTPException` from a service leaks a web
> concern downward. A stricter layering raises a domain error and lets the route map it to a
> 404. For this repo's size the pragmatic version is fine — just know the seam exists.)*

**✓ CHECKPOINT (loader alone, no web server):** from `backend/`, prove the service runs by
itself against your live DB —
```sh
cd backend && uv run python -c "
import asyncio
from app.db import SessionLocal
from app.grounding import build_deps
async def main():
    async with SessionLocal() as s:
        print(await build_deps(s, 1))
asyncio.run(main())
" && cd ..
```
prints a `Deps(concern='grinding when braking', verdict=..., top_cause='brakes', ...)`. The
fact that you can run it with **no FastAPI at all** is the proof the layering worked.

### 2c — the route → `backend/app/main.py`

Now `main.py` only does wiring. Add the imports, then the route — and notice how short the
route reads: validate input → load deps → run agent → stream.

```python
# add near the top, with the other imports:
import asyncio
import json

from fastapi.responses import StreamingResponse

from .agent import agent
from .grounding import build_deps
from .schemas import TurnRequest   # alongside your existing RepairOrderOut, DiagnosisOut import
```
> `Depends`, `get_session`, and `AsyncSession` are already imported in your `main.py` from
> Phase 1/2 — the route below reuses them. The genuinely new imports are the four above.

```python
@app.post("/chat/turn")
async def chat_turn(req: TurnRequest, session: AsyncSession = Depends(get_session)):
    deps = await build_deps(session, req.repair_order_id)  # 404s here, before streaming starts

    async def event_stream():
        result = await agent.run("Ask the single best next diagnostic question.", deps=deps)
        q = result.output  # a validated Question
        # 1) stream the text word-by-word so the panel "types" it
        for word in q.text.split():
            yield f"data: {json.dumps({'type': 'token', 'text': word + ' '})}\n\n"
            await asyncio.sleep(0.04)
        # 2) then the choices, then a done marker
        yield f"data: {json.dumps({'type': 'choices', 'choices': [c.model_dump() for c in q.choices]})}\n\n"
        yield 'data: {"type": "done"}\n\n'

    return StreamingResponse(event_stream(), media_type="text/event-stream")
```
> SSE format: each frame is `data: <payload>\n\n`. The blank line (`\n\n`) is the frame
> delimiter — forget it and the client can't tell frames apart.
>
> Why `build_deps` runs **before** the inner `event_stream` (and before the `return`): a
> missing RO must raise a clean `404` *now*, while it's still a normal HTTP response. Once
> `StreamingResponse` starts sending frames, the status line is already on the wire — you
> can't take it back.

**✓ CHECKPOINT (the route):** with the backend running,
```sh
curl -N -s -X POST localhost:8000/chat/turn -H 'Content-Type: application/json' -d '{"repair_order_id":1}'
```
streams `data: {"type":"token", ...}` frames, then a `choices` frame, then `done`.
(`-N` disables curl's buffering so you see it arrive live.)

---

## Substep 3 — The panel consumes the stream

**Why:** read the SSE body incrementally and render it. The reader loop below is the
**manual `.next()` form** of async iteration (worksheet 04b ex03) — `reader.read()` in a
`while` loop — the lower-level twin of `for await` (04b ex13).

**Add to `extension/src/sidepanel/App.tsx`** — but organize by **domain**, not by habit. This
component now has three state groups, and only one of them earns a reducer:

| State group | Shape | Tool |
| --- | --- | --- |
| **Page** — `ro`, `error` | loaded once / independent flags | `useState` (Phase 1) |
| **Diagnostics** — `diag`, `busy` | one request → one result | `useState` (Phase 2) |
| **Dialog** — the agent turn | a multi-step *streaming machine* | **`useReducer`** (new) |

Only the **dialog** is a machine — four values (`status/text/choices/selected`) that change
together through *idle → streaming → ready*, where the next value depends on the last. That's
what earns a reducer. Diagnostics is a plain request→result and the page flags are
independent, so a reducer there would be ceremony — they **stay `useState`**. And keep the two
domains apart: don't fold the dialog and the diagnostics into one blob — different shapes,
different tools.

First the dialog machine — put it above the component, like a tiny module:
```tsx
type Choice = { id: string; label: string };
type Turn = {
  status: 'idle' | 'streaming' | 'ready';
  text: string;
  choices: Choice[];
  selected: string | null;
};
const initialTurn: Turn = { status: 'idle', text: '', choices: [], selected: null };

function turnReducer(s: Turn, a: any): Turn {
  switch (a.type) {
    case 'ask':     return { status: 'streaming', text: '', choices: [], selected: null };
    case 'token':   return { ...s, text: s.text + a.text };   // reads LIVE s.text — never stale
    case 'choices': return { ...s, choices: a.choices };
    case 'done':    return { ...s, status: 'ready' };
    case 'pick':    return { ...s, selected: a.id };
    default:        return s;
  }
}
```
> The `status` enum makes **impossible states unspellable** — you can't be `streaming` *and*
> have a `selected` answer at once, the way four loose booleans would allow. And because a
> reducer always receives the live `s`, the `token` accumulation needs no functional-updater
> trick and no ref: the stale-closure problem is designed out instead of patched around.

Inside the component the three groups sit side by side — and `useReducer` joins the import:
```tsx
import { useEffect, useReducer, useState } from 'react';

// PAGE + DIAGNOSTICS (Phase 1/2) stay useState — simple/local, not a machine:
//   const [ro, setRo] = useState<ScrapedRO | null>(null);    const [error, setError] = ...
//   const [diag, setDiag] = useState<Diagnosis | null>(null); const [busy, setBusy] = useState(false);

// DIALOG (new) is a streaming machine → a reducer:
const [turn, dispatch] = useReducer(turnReducer, initialTurn);
```

Now the handler. The loop body collapses to a single `dispatch`, because every SSE frame the
server sends (`{type:'token', …}`, `{type:'choices', …}`) **is already a valid action**:
```tsx
async function askAgent() {
  dispatch({ type: 'ask' }); // one event resets text+choices+selected and flips to streaming

  const res = await fetch('http://localhost:8000/chat/turn', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ repair_order_id: 1 }),
  });

  const reader = res.body!.getReader();
  const decoder = new TextDecoder();
  let buf = '';
  try {
    while (true) {
      const { done, value } = await reader.read(); // ← manual pull, like gen.next()
      if (done) break;
      buf += decoder.decode(value, { stream: true });
      const frames = buf.split('\n\n');
      buf = frames.pop() ?? ''; // keep any half-received frame for next read
      for (const frame of frames) {
        if (!frame.startsWith('data: ')) continue;
        dispatch(JSON.parse(frame.slice(6))); // the wire payload IS the action — no if/else ladder
      }
    }
  } finally {
    dispatch({ type: 'done' }); // ALWAYS settle to 'ready', however the stream ends
  }
}
```
**Why this stays robust (the state-management point).** A render is a *photograph* — `askAgent`
captures the state from the render that created it (the overreacted "each render has its own
everything" rule). The reducer is what makes that safe here:

- **No stale tokens.** The `token` action returns `{ ...s, text: s.text + a.text }`, and `s` is
  always the *live* state React hands the reducer — so the dozens of token dispatches inside one
  render's photograph still accumulate correctly. (With raw `useState` you'd have to remember
  the functional `setQText(t => t + …)`; the reducer gives you that by construction.)
- **No stuck button.** Re-enabling lives in `finally` as `dispatch({type:'done'})`, so a stream
  that dies mid-flight — server crash, dropped socket, no `done` frame — still settles to
  `ready` instead of hanging on "Thinking…". Same instinct as your `onPick`, which always lands
  on `setBusy(false)`.

> **Going further (optional).** The reducer keeps *state* coherent, but it doesn't stop two
> *fetches*. `disabled={turn.status === 'streaming'}` blocks the ordinary double-click; two
> clicks in the same frame (before the re-render) could still start two streams. You can't guard
> with `if (turn.status === 'streaming') return` — that reads the frozen snapshot. The robust
> fix is a `useRef` read synchronously (`if (busyRef.current) return; busyRef.current = true;` …
> reset in `finally`) — the post's "read the *latest* value" escape hatch. Not needed for the demo.

And the render, after your "Sound diagnosis" block — read straight off `turn`:
```tsx
<h3>Ask the assistant</h3>
<button onClick={askAgent} disabled={turn.status === 'streaming'}>
  {turn.status === 'streaming' ? 'Thinking…' : 'Ask the next question'}
</button>
{turn.text && <p style={{ marginTop: 8 }}>{turn.text}</p>}
{turn.choices.map((c) => (
  <button
    key={c.id}
    onClick={() => dispatch({ type: 'pick', id: c.id })}
    disabled={turn.selected !== null}
    style={{ display: 'block', margin: '4px 0', textAlign: 'left',
             fontWeight: turn.selected === c.id ? 700 : 400 }}
  >
    {c.label}
  </button>
))}
{turn.selected && <p>You picked <strong>{turn.selected}</strong> — (next turn comes in Phase 5).</p>}
```

Rebuild + reload:
```sh
pnpm --filter extension build   # then reload ↻ in chrome://extensions
```

**✓ CHECKPOINT (the slice):** on the fake shop page, open the panel → click **Ask the next
question** → the question **types in word-by-word**, then **3 choice buttons** appear →
click one and it locks in. (`repair_order_id` is hardcoded to the Civic for now.)

---

## Phase 3 is done when…

Clicking "Ask" streams a grounded multiple-choice question into the panel and you can pick
a choice. You've now wired: a **Pydantic AI agent** with **typed structured output**,
**grounded** via `deps` + a dynamic system prompt, a keyless **FunctionModel** fallback, an
**SSE** async-generator endpoint, and a React **stream reader** that renders it live.

With `QWEN_BASE_URL` pointed at your Modal endpoint, the *same code* asks **your own**
Qwen2.5-14B for a genuinely grounded question about the Civic — on your serverless GPU, no
external API key, scaled to zero when idle. That's the demo's "wow" (and the architecture
story).

## Rust spots to watch

- 🏗️ keep `main.py` to **routing only**: `TurnRequest` lives in `schemas.py`, `build_deps`
  in `grounding.py`, and the import arrow points **one way** (`grounding` imports `Deps` from
  `agent`, never the reverse) so the agent module stays free of the DB. The tell you got it
  right: `build_deps` runs in a plain `python -c` script with no FastAPI.
- 🐍 with `output_type=SomeModel`, a `FunctionModel` must return a **`ToolCallPart`** with
  `info.output_tools[0].name` (structured output rides a tool call) — a `TextPart` would
  fail output validation.
- 🐍 build `deps` **before** returning `StreamingResponse` so a 404 raises normally; once
  the stream starts you can't send a clean HTTP error.
- 🐍 every SSE frame ends with a **blank line** (`\n\n`); the final `done` frame too.
- ⚛️ organize state by **domain**: the dialog turn (`status/text/choices/selected`) is a
  streaming machine → **`useReducer`**; the diagnostics (`diag/busy`) and page flags
  (`ro/error`) are simple/local → **`useState`**. Don't merge the two domains, and don't force
  `useState`-shaped state into a reducer.
- ⚛️ a reducer reads the **live** state (`s.text + a.text`), so the token accumulation never
  captures a stale snapshot — the functional-updater trick `useState` would need is built in.
- ⚛️ settle the button in **`finally`** via `dispatch({type:'done'})`, not only on the server's
  `done` frame — a stream that dies without one would otherwise hang on "Thinking…" forever.
- ⚛️ `TextDecoder(..., {stream: true})` + buffering the trailing partial frame: chunks split
  mid-frame, so never `JSON.parse` the leftover until the next `\n\n` arrives.
- 🔑 the Modal endpoint **must** serve with tool-calling on (`--enable-auto-tool-choice
  --tool-call-parser hermes`) — Pydantic AI's structured output rides on tool calls, so
  without it the agent can't return a typed `Question`. The keyless path sidesteps this.
- 🐢 first call after idle is a **cold start** (~1–2 min to load Qwen + boot vLLM); set
  `min_containers=1` before the live demo so it's instant, then back to `0` to stop billing.
- 📦 the Modal image pins `transformers==4.57.0`, which pip flags as **yanked** ("setup
  issues"). It still installs and serves fine — but if a future deploy breaks on it, the
  clean fix is to **drop the explicit pin** and let `vllm==0.11.0` pull its own compatible
  `transformers`, rather than guess a patch version that fights vLLM's requirements.
- ✅ this endpoint is **deployed and verified** (`adamsohn1--mech-qwen-serve-serve.modal.run`):
  `/v1/models` serves Qwen2.5-14B and the agent gets a real typed `Question` back through it
  — so the Substep-1b "not yet smoke-tested" warning no longer applies to *your* deploy.

---

*Next: Lesson 04 — widen the data. Seed all 5 cars with full maintenance history, compute
what's due (`maintenance-state` / `recommendations`), and let each car drive its own sound
bite. Then Lesson 05 turns this one turn into the full multi-turn workflow → priced
recommendation. Tell me when the question streams in and I'll write it.*
