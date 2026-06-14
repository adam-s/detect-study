# Inference path — extension → backend → model

How a car-noise clip becomes a diagnosis and a chat conversation, end to end.

> **The one big idea.** There are **two separate "brains,"** and only one of them
> is on Modal:
>
> 1. **Audio diagnosis** (sound → broken part) runs **locally**. The TypeScript
>    backend shells out to a Python script (`predict.py`) as a subprocess.
> 2. **Chat questions** (the follow-up Q&A) call a **Qwen LLM hosted on Modal**
>    over plain HTTPS.
>
> "Extension → backend → Modal" is really *two* paths that share the same backend.

---

## 1. The two brains at a glance

```mermaid
flowchart LR
    subgraph EXT["Chrome extension (React side panel)"]
        UI["App.tsx<br/>side panel UI"]
    end

    subgraph BE["Backend — TypeScript / Hono"]
        UP["/sound/upload<br/>main.ts:60"]
        TURN["/chat/:id/turn<br/>main.ts:85"]
        DIAG["diagnose()<br/>diagnose.ts:38"]
        AGENT["askQuestion()<br/>agent.ts:59"]
    end

    subgraph LOCAL["Audio brain — LOCAL (no Modal)"]
        PY["predict.py<br/>CLAP + scikit-learn"]
    end

    subgraph CLOUD["Chat brain — MODAL (cloud GPU)"]
        QWEN["Qwen2.5-14B<br/>serve_qwen.py"]
    end

    UI -- "POST audio clip" --> UP
    UP -- "spawn subprocess" --> DIAG
    DIAG -- "uv run predict.py --json" --> PY
    PY -- "diagnosis JSON (stdout)" --> DIAG

    UI -- "POST each chat turn" --> TURN
    TURN --> AGENT
    AGENT -- "HTTPS /v1/chat/completions" --> QWEN

    classDef cloud fill:#e3f2fd,stroke:#1976d2;
    classDef local fill:#e8f5e9,stroke:#388e3c;
    class QWEN cloud
    class PY local
```

**Read it as:** audio diagnosis goes down the green (local) path; chat questions
go down the blue (Modal) path. The backend is the hub that owns both.

---

## 2. Audio diagnosis — the full request (sequence)

This is the inference most people mean by "the model." Note that the backend
(TypeScript) and the model (Python) are **different languages talking through a
pipe** — TS can't call Python functions directly, so it runs the script as a
command-line program and reads its stdout.

```mermaid
sequenceDiagram
    autonumber
    participant U as User
    participant UI as Side panel<br/>(App.tsx)
    participant BE as Backend route<br/>(main.ts)
    participant SP as diagnose()<br/>(diagnose.ts)
    participant PY as predict.py
    participant DB as Postgres

    U->>UI: pick / upload a clip
    UI->>BE: POST /sound/upload<br/>FormData{ file, repair_order_id }
    BE->>BE: write .wav to uploads/
    BE->>SP: diagnose(path)
    SP->>PY: spawn `uv run app/predict.py clip.wav --json`
    Note over PY: embed audio with CLAP →<br/>3 scikit-learn classifiers
    PY-->>SP: diagnosis JSON on stdout
    SP-->>BE: DiagnosisResult
    BE->>DB: INSERT into diagnosis
    BE-->>UI: JSON { verdict, fault_probability, top_causes }
    UI-->>U: render diagnosis card
```

### What `predict.py` does inside (the model itself)

`sound-diagnostics/app/predict.py:84`

```mermaid
flowchart TD
    A["clip.wav"] --> B["embed():<br/>CLAP neural net<br/>audio → ~512 numbers"]
    B --> C{"3 frozen<br/>scikit-learn heads"}
    C --> D["kind head<br/>fault vs normal"]
    C --> E["knock head<br/>engine knock?"]
    C --> F["cause head<br/>which part? (top-3)"]
    D --> G["fault_probability + verdict"]
    E --> G
    F --> G
    G --> H["JSON to stdout"]
```

1. **`embed(audio)`** — runs the clip through **CLAP** (an off-the-shelf
   audio model) to turn sound into a fixed-length list of numbers (a
   "fingerprint"). It averages a few time-windows for stability.
2. **Three small classifiers** (a saved `.joblib`) each read that fingerprint and
   answer one question: *fault?*, *knock?*, *which part?*.
3. It prints `fault_probability`, a `verdict`, and the top-3 `top_causes` as JSON.

---

## 3. Chat turns — the Modal path (SSE streaming)

After the diagnosis, the panel opens a chat. Each turn the backend decides
(via a Mastra branching workflow) whether to **ask another question** (call Qwen
on Modal) or **give the final estimate** (read static NAPA/RepairPal JSON).

```mermaid
sequenceDiagram
    autonumber
    participant UI as Side panel<br/>(App.tsx)
    participant BE as /chat/:id/turn<br/>(main.ts)
    participant WF as workflow.ts<br/>(branch)
    participant AG as agent.ts
    participant QW as Qwen on Modal
    participant EST as estimates.ts

    UI->>BE: POST /chat/:id/turn { answer }
    BE->>WF: nextTurn(id, answer)
    alt fewer than N answers → ASK
        WF->>AG: askQuestion(deps, turnIndex)
        AG->>QW: HTTPS /v1/chat/completions
        QW-->>AG: { text, choices }
    else enough answers → RECOMMEND
        WF->>EST: estimateFor(roNumber)
        EST-->>WF: itemized estimate (NAPA JSON)
    end
    WF-->>BE: Question | Recommendation
    BE-->>UI: SSE stream (token… choices/recommendation… done)
    UI-->>UI: render word-by-word, then card
```

The "Modal call" is not exotic: it's a normal HTTPS POST to an OpenAI-compatible
endpoint that *happens* to run on a Modal GPU. The connection is just a URL in
the env file (`QWEN_BASE_URL=https://…modal.run/v1`), wired up at `agent.ts:44`.

---

## 4. Where each hop lives (file map)

| # | Hop | File:line | What it does |
|---|-----|-----------|--------------|
| 1 | Upload audio | `extension/src/sidepanel/App.tsx:157` | `fetch POST /sound/upload` with `FormData{ file, repair_order_id }` |
| 2 | Receive + store | `backend-typescript/src/main.ts:60` | save `.wav`, call `diagnose()`, insert row, return JSON |
| 3 | Subprocess bridge | `backend-typescript/src/diagnose.ts:38` | `spawn('uv', ['run', 'app/predict.py', wav, '--json'])`; 180 s timeout + fallback |
| 4 | Model inference | `sound-diagnostics/app/predict.py:84` | CLAP embedding → 3 scikit-learn heads → diagnosis JSON |
| 5 | Diagnosis card | `extension/src/sidepanel/App.tsx:300+` | render verdict + cause bars |
| 6 | Start chat | `backend-typescript/src/main.ts:79` | create `chatSession`, return `session_id` |
| 7 | Chat turn | `backend-typescript/src/main.ts:85` | run workflow, stream SSE |
| 7a | Branch logic | `backend-typescript/src/workflow.ts:76` | ask question (turns 1–2) vs recommend (turn 3+) |
| 7b | Ask via Qwen | `backend-typescript/src/agent.ts:59` | `agent.generate(groundingPrompt, …)` → Modal |
| 7c | Build estimate | `backend-typescript/src/estimates.ts:33` | read `priority_ros.json` / `parts_index.json` |
| 8 | Modal serving | `sound-diagnostics/modal/serve_qwen.py` | the GPU endpoint behind `QWEN_BASE_URL` |

---

## 5. Request / response shapes

**`POST /sound/upload`** → returns:

```json
{
  "file": "clip.wav",
  "fault_probability": 0.82,
  "verdict": "likely fault",
  "engine_knock_probability": 0.05,
  "top_causes": [
    { "part": "brakes", "p": 0.71, "note": "worn brake pads/rotors" },
    { "part": "belt",   "p": 0.12, "note": "serpentine/accessory belt" }
  ]
}
```

**`POST /chat/:id/turn`** → returns an SSE stream of newline-delimited frames:

```
data: {"type":"token","text":"When "}
data: {"type":"token","text":"does "}
data: {"type":"choices","choices":[{"id":"braking","label":"Only while braking"}]}
data: {"type":"done"}
```

---

## 6. Why it's built this way (the takeaways)

- **Language bridge by subprocess.** The model is Python (CLAP, scikit-learn,
  librosa); the backend is TypeScript. Rather than reimplement the model or run a
  Python server, the backend just *runs the script and reads stdout* — the same
  trick `pipeline/fusion.py:83` uses to call the `claude` CLI. Simple, language-
  agnostic, and easy to swap.
- **Local vs cloud by cost/shape.** The audio model is small (embeddings + a
  RandomForest) and runs fine on a laptop, so it stays local. The chat model is a
  14B-parameter LLM that needs a GPU, so it lives on Modal and is reached over
  HTTP like any API.
- **Graceful fallbacks everywhere.** If `predict.py` crashes or times out, the
  backend returns a canned diagnosis (`diagnose.ts:18`); if Qwen fails, the agent
  returns canned questions (`agent.ts`). The demo never hard-fails.
- **SSE for feel.** Chat replies stream word-by-word so the UI feels alive,
  instead of waiting for the whole answer.
```
