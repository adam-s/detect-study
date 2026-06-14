# 02 · Typed contracts (Class)

The **typed turns** the workflow emits and the panel renders — the contract between the AI
and the UI. These are Pydantic models (`agent.py`, `workflow.py`, `estimates.py`); the
agent's `output_type` is the union `Question | RecommendationCard`.

```mermaid
classDiagram
  class Question {
    +str text
    +list~Choice~ choices
  }
  class Choice {
    +str id
    +str label
  }
  class RecommendationCard {
    +str summary
    +Estimate estimate
  }
  class Estimate {
    +str operation
    +float labor_low
    +float labor_high
    +float total_low
    +float total_high
    +list~EstimatePart~ parts
  }
  class EstimatePart {
    +str part
    +str position
    +int quantity
    +float price_low
    +float price_high
    +str image
    +str napa_title
    +str pid
  }
  class Deps {
    +str concern
    +str verdict
    +float fault_probability
    +str top_cause
    +list~str~ red_items
  }

  Question "1" o-- "many" Choice
  RecommendationCard "1" o-- "0..1" Estimate
  Estimate "1" o-- "many" EstimatePart
  note for Deps "grounding injected into the agent (sound diagnosis + red inspection items)"
```

### How they flow on the wire (SSE)
Each chat turn streams frames; the frame's `type` tells the panel which widget to render:

| Frame | Carries | Renders as |
|-------|---------|-----------|
| `token` | a word of text | the streaming bubble text |
| `choices` | `Choice[]` | a **Question** card with chips |
| `recommendation` | `summary` + `Estimate` | the **priced estimate** card (with NAPA photos) |
| `done` | — | settle the turn |

> **The architecture point:** the LLM is *forced* to return a typed `Question` (Pydantic AI
> validates it), and the `RecommendationCard.estimate` is **computed** from RepairPal data —
> the model never invents a price. Discriminated, typed turns → generative-UI widgets.
