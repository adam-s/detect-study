# Lesson 02 — Sound → fault (Phase 2), spelled out

> Companion to [00-MASTER-PLAN.md](../plan/00-MASTER-PLAN.md) Phase 2. Phase 1 put the
> Civic's repair order in the side panel. Now we add the **sound**: upload a clip, run it
> through the existing `sound-diagnostics/app/predict.py`, and show a structured fault.
>
> ```
> panel upload button ──▶ POST /sound/upload ──▶ predict.py (subprocess) ──▶ {verdict, top_causes}
>                                                     │  store in Postgres
>                                                     ▼
>                                       panel renders "likely fault · brakes 71%"
> ```
>
> **HOW TO USE THIS LESSON.** Type every block, read the *why*, run each `✓ CHECKPOINT`.
> Run from the repo root unless told otherwise.
>
> **The architecture decision (and why):** `predict.py` is a heavy, self-contained `uv`
> script — its own Python 3.11 + torch + transformers + a 600 MB CLAP model. We do **not**
> want any of that in the backend's environment. So the backend calls it as a **subprocess**
> across that clean boundary, and falls back to a **canned diagnosis** if the model isn't
> warmed up — so the demo always shows something. (A real product would put the model behind
> its own inference service; subprocess is the right size for this harness.)

---

## Substep 1 — The diagnosis model + the `diagnose()` wrapper

**Why:** we need somewhere to store the result, and a function that turns a `.wav` path
into the structured fault — live when possible, canned when not.

Add the upload dep (from `backend/`):
```sh
cd backend && uv add python-multipart && cd ..
```
> FastAPI needs `python-multipart` to parse file uploads / form fields. Without it,
> `UploadFile`/`Form` make the app fail to start.

**Add to `backend/app/models.py`** — one new table (`JSON` column holds the cause list):
```python
from sqlalchemy import JSON, ForeignKey, String  # add JSON to the existing import
# ...existing models...


class Diagnosis(Base):
    __tablename__ = "diagnosis"
    id: Mapped[int] = mapped_column(primary_key=True)
    repair_order_id: Mapped[int] = mapped_column(ForeignKey("repair_order.id"))
    filename: Mapped[str]
    fault_probability: Mapped[float]
    verdict: Mapped[str]
    engine_knock_probability: Mapped[float]
    top_causes: Mapped[list[dict]] = mapped_column(JSON)  # [{part, p, note}, ...]
```
> `JSON` stores the cause list as a JSON column (Postgres maps it to `jsonb`). For a typed
> Postgres-native column you could use `from sqlalchemy.dialects.postgresql import JSONB`;
> plain `JSON` keeps the lesson portable.

**`backend/app/diagnose.py`** — the live-with-fallback wrapper:
```python
import asyncio
import json
from pathlib import Path

# backend/app/diagnose.py → parents[2] is the repo root → the sibling sound-diagnostics/
SOUND_DIR = Path(__file__).resolve().parents[2] / "sound-diagnostics"
PREDICT = SOUND_DIR / "app" / "predict.py"

# Shown when live inference isn't available — keeps the Civic's brake story working.
CANNED = {
    "fault_probability": 0.82,
    "verdict": "likely fault",
    "engine_knock_probability": 0.05,
    "top_causes": [
        {"part": "brakes", "p": 0.71, "note": "worn brake pads/rotors — inspect brakes"},
        {"part": "belt", "p": 0.12, "note": "serpentine/accessory belt or tensioner"},
        {"part": "accessories", "p": 0.06, "note": "alternator / starter / battery / A-C"},
    ],
}


async def diagnose(wav: Path) -> dict:
    """Run predict.py as a subprocess; fall back to a canned result on any failure."""
    try:
        proc = await asyncio.create_subprocess_exec(
            "uv", "run", str(PREDICT), str(wav), "--json",
            cwd=str(SOUND_DIR),
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
        )
        out, _err = await asyncio.wait_for(proc.communicate(), timeout=180)
        if proc.returncode == 0:
            return json.loads(out.decode())
    except (TimeoutError, json.JSONDecodeError, FileNotFoundError, OSError):
        pass  # uv missing / model cold / bad output → use the fallback
    return {"file": wav.name, **CANNED}
```

Read the `predict.py` output shape (its `--json` mode) so you know the contract you're
parsing — `fault_probability`, `verdict`, `engine_knock_probability`, and
`top_causes: [{part, p, note}]`. That dict is the boundary between the two worlds.

**✓ CHECKPOINT:** `cd backend && uv run python -c "from app.diagnose import diagnose, CANNED; print('ok', CANNED['verdict'])" && cd ..` prints `ok likely fault`.

---

## Substep 2 — The `POST /sound/upload` endpoint

**Why:** accept the file, save it, diagnose it, store the row, return the structured fault.

**Add to `backend/app/schemas.py`** — the response shape:
```python
class CauseOut(BaseModel):
    part: str
    p: float
    note: str


class DiagnosisOut(BaseModel):
    file: str
    fault_probability: float
    verdict: str
    engine_knock_probability: float
    top_causes: list[CauseOut]
```

**Add to `backend/app/main.py`** — new imports + the route:
```python
import shutil
from pathlib import Path

from fastapi import File, Form, UploadFile

from .diagnose import diagnose
from .models import Diagnosis
from .schemas import DiagnosisOut

UPLOAD_DIR = Path(__file__).resolve().parent / "uploads"
UPLOAD_DIR.mkdir(exist_ok=True)


@app.post("/sound/upload", response_model=DiagnosisOut)
async def upload_sound(
    repair_order_id: int = Form(...),
    file: UploadFile = File(...),
    session: AsyncSession = Depends(get_session),
):
    # save the upload to disk — `with` guarantees the handle closes (BASIC §5)
    dest = UPLOAD_DIR / Path(file.filename or "clip.wav").name
    with dest.open("wb") as f:
        shutil.copyfileobj(file.file, f)

    result = await diagnose(dest)  # live subprocess, or canned fallback

    session.add(
        Diagnosis(
            repair_order_id=repair_order_id,
            filename=dest.name,
            fault_probability=result["fault_probability"],
            verdict=result["verdict"],
            engine_knock_probability=result["engine_knock_probability"],
            top_causes=result["top_causes"],
        )
    )
    await session.commit()
    return result
```

**Recreate the schema** so the new `diagnosis` table exists (seed re-runs `create_all`):
```sh
cd backend && uv run python -m app.seed && cd ..
```
Add `uploads/` to `.gitignore` (don't commit uploaded clips):
```gitignore
backend/app/uploads/
```

**✓ CHECKPOINT (canned path — instant):** with the backend running
(`uv run uvicorn app.main:app --reload`), upload any small file:
```sh
echo "not really audio" > /tmp/clip.wav
curl -s -F "repair_order_id=1" -F "file=@/tmp/clip.wav" localhost:8000/sound/upload | python3 -m json.tool
```
returns a `DiagnosisOut` — `"verdict": "likely fault"`, `top_causes[0].part == "brakes"`.
(That's the **fallback** firing, because a text file isn't a real clip — which proves the
fallback works.)

---

## Substep 3 — (Optional) warm up real inference

**Why:** the canned path always works, but the *real* model is right there. Do this once if
you want genuine inference in the demo. **First run is slow** — `uv` installs torch +
transformers and downloads the ~600 MB CLAP model; after that it's a few seconds per clip.

```sh
cd sound-diagnostics
uv run app/predict.py "$(ls data/training/smoke/*.wav | head -1)" --json
cd ..
```
> Note the `*.wav` glob — that `smoke/` folder also holds a `manifest.jsonl`, and pointing
> `predict.py` at a non-audio file gives `LibsndfileError: Format not recognised`.

**✓ CHECKPOINT:** it prints real JSON (`fault_probability`, `top_causes`, …). Once this
works from the CLI, your `/sound/upload` endpoint will return **live** results for real
`.wav` files (and still fall back for junk input).

> For the Civic's brake-grind story specifically, upload a clip you trust to be a brake
> grind. On an arbitrary smoke clip the model returns whatever it hears — the canned
> fallback is what guarantees the on-message "brakes" result for the scripted demo.

---

## Substep 4 — The panel's upload button

**Why:** close the loop in the UI. The side panel gets a file input; on pick, it POSTs the
clip to the backend and renders the returned fault.

**Update `extension/manifest.json`** — let the panel reach the backend (add `:8000`):
```json
  "host_permissions": ["http://localhost:5173/*", "http://localhost:8000/*"],
```
> An extension page can only fetch a cross-origin URL it has **host permission** for. We
> added `5173` in Lesson 01 for the content script; `8000` lets the panel call the API.

**Update `extension/src/sidepanel/App.tsx`** — add the diagnosis state, the upload handler,
and the render. New pieces (keep your existing RO rendering):
```tsx
import { useEffect, useState } from 'react';
import type { ScrapedRO } from '../shared/types';

type Cause = { part: string; p: number; note: string };
type Diagnosis = {
  verdict: string;
  fault_probability: number;
  engine_knock_probability: number;
  top_causes: Cause[];
};

const COLOR: Record<string, string> = { red: '#c0392b', yellow: '#b8860b', green: '#2e7d32' };

export function App() {
  const [ro, setRo] = useState<ScrapedRO | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [diag, setDiag] = useState<Diagnosis | null>(null);
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    let cancelled = false;
    (async () => {
      const [tab] = await chrome.tabs.query({ active: true, currentWindow: true });
      if (!tab?.id) return setError('No active tab.');
      try {
        const scraped: ScrapedRO | null = await chrome.tabs.sendMessage(tab.id, { type: 'GET_RO' });
        if (!cancelled) scraped ? setRo(scraped) : setError('No repair order on this page.');
      } catch {
        if (!cancelled) setError('Open the fake shop site (localhost:5173), then reopen this panel.');
      }
    })();
    return () => {
      cancelled = true;
    };
  }, []);

  async function onPick(e: React.ChangeEvent<HTMLInputElement>) {
    const file = e.target.files?.[0];
    if (!file) return;
    setBusy(true);
    setDiag(null);
    const form = new FormData();
    form.append('file', file);
    form.append('repair_order_id', '1'); // the Civic; real RO→id mapping comes later
    const res = await fetch('http://localhost:8000/sound/upload', { method: 'POST', body: form });
    setDiag(await res.json());
    setBusy(false);
  }

  if (error) return <p style={{ padding: 16 }}>{error}</p>;
  if (!ro) return <p style={{ padding: 16 }}>Reading the page…</p>;

  return (
    <div style={{ fontFamily: 'system-ui', padding: 16 }}>
      <h2>{ro.roNumber}</h2>
      <p>
        {ro.vehicle.year} {ro.vehicle.make} {ro.vehicle.model} · {ro.vehicle.mileage.toLocaleString()} mi
      </p>
      <p style={{ fontStyle: 'italic' }}>“{ro.concern}”</p>

      <h3>Inspection</h3>
      <ul style={{ listStyle: 'none', padding: 0 }}>
        {ro.items.map((it, i) => (
          <li key={i} style={{ borderLeft: `4px solid ${COLOR[it.severity]}`, padding: '4px 8px', margin: '4px 0' }}>
            <strong>{it.group}</strong> — {it.name} <em>({it.note})</em>
          </li>
        ))}
      </ul>

      <h3>Sound diagnosis</h3>
      <input type="file" accept="audio/*,.wav" onChange={onPick} />
      {busy && <p>Analyzing…</p>}
      {diag && (
        <div style={{ marginTop: 8 }}>
          <p>
            <strong>{diag.verdict}</strong> (fault p={diag.fault_probability.toFixed(2)})
          </p>
          <ul style={{ listStyle: 'none', padding: 0 }}>
            {diag.top_causes.map((c, i) => (
              <li key={i}>
                {Math.round(c.p * 100)}% — <strong>{c.part}</strong> <em>{c.note}</em>
              </li>
            ))}
          </ul>
        </div>
      )}
    </div>
  );
}
```

Rebuild + reload:
```sh
pnpm --filter extension build   # then hit reload ↻ in chrome://extensions
```

**✓ CHECKPOINT (the slice):** on the fake shop page, open the panel → it shows the Civic →
pick a `.wav` (any file works thanks to the fallback) → **"likely fault · brakes 71%"**
appears under "Sound diagnosis."

---

## Phase 2 is done when…

The panel uploads a clip and renders a structured fault, and a `diagnosis` row lands in
Postgres:
```sh
docker compose exec -T db psql -U detect -d detect -c "select filename, verdict, fault_probability from diagnosis;"
```

You added: a FastAPI **file upload**, a **subprocess** bridge to a separate Python world
with a graceful **fallback**, a **JSON** column, and a React **FormData** upload with
loading/result states.

## Rust spots to watch

- 🐍 forget `python-multipart` → the app won't start (`Form`/`UploadFile` need it).
- 🐍 the subprocess inherits the server's `PATH`; if `uv` isn't found you'll silently get
  the **fallback** (that's the `FileNotFoundError` branch) — check the CLI works first.
- 🐍 `predict.py` prints JSON on **stdout**; HF/torch noise goes to **stderr** — we only
  parse stdout, and bad output → fallback.
- 🧩 panel → backend fetch needs `http://localhost:8000/*` in `host_permissions`, else the
  POST is blocked.
- ⚛️ `setBusy(true)` before the `await`, `setBusy(false)` after — otherwise the spinner
  never shows or never clears.

---

*Next: Lesson 03 — the agent. A Pydantic AI agent, grounded by this diagnosis + the red
inspection items, streams its first multiple-choice question into the panel over SSE. Tell
me when the upload renders a fault and I'll write it.*
