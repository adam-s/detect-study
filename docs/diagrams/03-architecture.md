# 03 · System architecture (Flow)

The four layers and what talks to what. Read left-to-right: the front end calls the backend,
which fans out to the AI models and the data.

```mermaid
flowchart LR
  subgraph FE["FRONT END"]
    SITE["Fake shop site<br/>React · Vite · :5173"]
    CS["Content script<br/>scrapes the DOM"]
    PANEL["Side panel<br/>React chat (the demo)"]
  end

  subgraph BE["BACKEND · FastAPI :8000"]
    ROUTES["main.py<br/>routes + SSE"]
    WF["workflow.py<br/>pydantic-graph"]
    AGENT["agent.py"]
    GROUND["grounding.py"]
    MAINT["maintenance.py"]
    EST["estimates.py"]
    DIAG["diagnose.py"]
  end

  subgraph AI["AI MODELS"]
    QWEN["Qwen 2.5-14B<br/>Modal · vLLM"]
    CLAP["predict.py<br/>CLAP · CPU"]
  end

  subgraph DATA["DATA"]
    PG[("Postgres")]
    NAPA["NAPA JSON + photos<br/>data/napa/"]
    CLIPS["bundled sound clips<br/>extension/clips/"]
  end

  SITE --> CS --> PANEL
  PANEL -->|"REST + SSE"| ROUTES
  ROUTES --> WF
  ROUTES --> GROUND
  ROUTES --> MAINT
  ROUTES --> EST
  ROUTES --> DIAG
  WF --> AGENT --> QWEN
  WF --> EST
  GROUND --> AGENT
  DIAG --> CLAP
  GROUND --> PG
  MAINT --> PG
  ROUTES --> PG
  EST --> NAPA
  ROUTES -->|"/parts/*.jpg"| NAPA
  PANEL -->|"play / attach"| CLIPS
```

### The layers
- **Front end** — the fake "Tekmetric" site shows a repair order; the **content script**
  scrapes it; the **side panel** is the AI chat (sound → diagnosis → questions → estimate).
- **Backend** — `main.py` is pure routing/SSE; everything it uses lives in a service module
  (`workflow`, `grounding`, `maintenance`, `estimates`, `diagnose`). One-way imports.
- **AI models** — **Qwen** generates the questions (typed); **`predict.py`** (CLAP) turns
  audio into a fault read. Both have safe fallbacks (keyless `FunctionModel`; canned diagnosis).
- **Data** — **Postgres** is the spine; **NAPA** estimates/photos are static reference data;
  the **clips** ship inside the extension.

### Endpoint map
| Path | Purpose |
|------|---------|
| `GET /repair-orders[/{id}]` | the car roster / one RO |
| `POST /sound/upload` | audio → `predict.py` → `diagnosis` |
| `POST /chat/sessions` · `POST /chat/{id}/turn` (SSE) · `POST /chat/{id}/cancel` | the workflow |
| `GET /vehicles/{id}/maintenance-state` · `/recommendations` | what's due |
| `GET /parts/{file}.jpg` | NAPA part photos for the estimate card |
