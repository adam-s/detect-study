# 05 · Sound → diagnosis (Sequence)

A clip (a bundled recording **or** the user's own upload) goes to the backend, which runs the
**CLAP** sound model as a subprocess and stores a typed diagnosis. The diagnosis grounds the
chat that follows.

```mermaid
sequenceDiagram
  autonumber
  participant Panel as Side panel
  participant API as main.py
  participant Diag as diagnose.py
  participant CLAP as predict.py (CLAP · CPU)
  participant DB as Postgres

  Panel->>Panel: pick bundled clip OR upload a file
  Panel->>API: POST /sound/upload (wav + repair_order_id)
  API->>API: save wav to uploads/
  API->>Diag: diagnose(wav)
  Diag->>CLAP: subprocess: uv run predict.py --json
  alt model available
    CLAP-->>Diag: {verdict, fault_probability, top_causes, engine_knock_probability}
  else cold / missing / timeout
    Diag-->>Diag: canned fallback (so the demo never breaks)
  end
  Diag-->>API: result dict
  API->>DB: insert DIAGNOSIS row
  API-->>Panel: DiagnosisOut (JSON)
  Panel->>Panel: render the diagnosis card<br/>(verdict + probability bars)
```

### Notes
- **Subprocess boundary** — `predict.py` is a heavy self-contained `uv` script (torch + CLAP);
  the backend shells out to it rather than importing it, with a **canned fallback** on any
  failure so a cold model never stalls the demo.
- **Honest output** — the model reports a fault *likelihood* + ranked *likely causes*, not a
  definitive part. That read (`verdict`, `top_cause`) becomes the agent's grounding next.
- **Stored** — each upload writes a `diagnosis` row keyed to the RO; the chat reads the latest.
