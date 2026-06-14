# 06 · A chat turn (Sequence) — the full path

**The centerpiece.** One turn crosses every layer: the panel posts an answer → the backend
runs the `pydantic-graph` workflow → it either asks **Qwen** for the next question or computes
a **RepairPal estimate** → streams it back as SSE → the panel renders the matching widget.
State lives in `chat_session` (resumable).

```mermaid
sequenceDiagram
  autonumber
  participant Panel as Side panel
  participant API as main.py (routes)
  participant WF as workflow.py (graph)
  participant DB as Postgres
  participant Gr as grounding.py
  participant Ag as agent.py
  participant Qwen as Qwen 14B (Modal)
  participant Est as estimates.py
  participant NAPA as NAPA assets

  Note over Panel,API: session created once: POST /chat/sessions → {session_id}

  Panel->>API: POST /chat/{id}/turn { answer? }  (opens SSE)
  API->>WF: next_turn(session, id, answer)
  WF->>DB: load chat_session.state  (answers so far)
  WF->>WF: run Graph — the `turn` step

  alt answers < QUESTION_TURNS  (keep asking)
    WF->>Gr: build_deps(repair_order_id)
    Gr->>DB: latest diagnosis + RED inspection items
    DB-->>Gr: verdict, top_cause, red_items
    Gr-->>WF: Deps (grounding)
    WF->>Ag: agent.run(prompt, deps)
    Ag->>Qwen: chat/completions (structured tool call)
    Qwen-->>Ag: Question { text, choices }
    Ag-->>WF: Question (validated)
    WF-->>API: Question
    API-->>Panel: SSE: token* → choices → done
    Panel->>Panel: render Question card (chips)
  else enough answers  (converge)
    WF->>Est: estimate_for(ro_number)
    Est->>NAPA: read priority_ros + parts_index
    NAPA-->>Est: itemized parts + photos + price range
    Est-->>WF: Estimate (computed, not generated)
    WF-->>API: RecommendationCard
    API-->>Panel: SSE: token* → recommendation → done
    Panel->>Panel: render Estimate card (parts + photos + $range)
  end

  WF->>DB: persist updated answers
  Note over Panel,API: car switch → POST /chat/{id}/cancel<br/>+ AbortController stops the stream
```

### The seams to point at
- **Backend = pure transport.** `main.py` only validates input and frames SSE. The decision
  ("ask or recommend") lives in `workflow.py` as a typed graph — testable with no FastAPI.
- **Grounding is real.** Before each question the agent gets `Deps` built from the *actual*
  sound diagnosis + the *red* inspection items — not free-association.
- **LLM runs the dialogue; data produces the verdict.** Qwen writes the questions; the
  **estimate is computed** from RepairPal data, so it can't hallucinate a quote.
- **One SSE protocol, two turn types.** `token*` then a *kind frame* (`choices` |
  `recommendation`) then `done` — the frame's type selects the widget ([02](02-typed-contracts.md)).
- **Resumable + cancellable.** Answers persist in `chat_session.state`; a car switch fires
  `/chat/{id}/cancel` and the client `AbortController` stops the in-flight Qwen stream.
