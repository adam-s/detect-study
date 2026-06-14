# 07 · The chat workflow (State)

The bounded conversation as a state machine. It always flows **sound → diagnosis →
question(s) → recommendation**, and a car switch resets it from any point. `QUESTION_TURNS`
(default 2) decides when "asking" converges to "recommending".

```mermaid
stateDiagram-v2
  [*] --> Sound : car loaded

  Sound --> Diagnosing : Analyze clip / Upload recording
  note right of Sound
    no clip on file →
    upload-only widget
  end note

  Diagnosing --> Asking : diagnosis stored, session created

  state Asking {
    [*] --> Question
    Question --> Answered : pick a choice / type an answer
    Answered --> Question : answers < QUESTION_TURNS
    Answered --> [*] : answers == QUESTION_TURNS
  }

  Asking --> Recommending : enough answers
  Recommending --> Done : estimate rendered
  Done --> [*]

  Sound --> Sound : switch car
  Diagnosing --> Sound : switch car (cancel + reset)
  Asking --> Sound : switch car (cancel + reset)
  Recommending --> Sound : switch car (cancel + reset)
```

### Where each state lives
| State | Backend | Front end |
|-------|---------|-----------|
| **Sound** | — | sound card (play / analyze / upload) |
| **Diagnosing** | `POST /sound/upload` → `predict.py` | typing indicator → diagnosis card |
| **Asking** | graph `turn` step → `agent.run` → Qwen | Question card (chips) + composer |
| **Recommending** | graph `turn` step → `estimate_for` | typing indicator |
| **Done** | — | Estimate card (parts + photos + $range) |

### The transitions that matter
- **Diagnosing → Asking** — needs the diagnosis stored first, so the first question is grounded.
- **Answered self-loop** — every answer appends to `chat_session.state.answers`; the count is
  the whole state machine (no extra flags).
- **switch car → Sound** — `resetChat()` fires `POST /chat/{id}/cancel` (clears server state)
  and an `AbortController` (stops the in-flight Qwen stream), then re-seeds the sound step.

> See the per-turn mechanics in [06-seq-chat-turn](06-seq-chat-turn.md); the persisted
> `chat_session.state` is what makes this resumable across requests.
