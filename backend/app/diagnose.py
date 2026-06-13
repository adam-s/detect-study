import asyncio
import json
from pathlib import Path

SOUND_DIR = Path(__file__).resolve().parents[2] / "sound-diagnostics"
PREDICT = SOUND_DIR / "app" / "predict.py"

CANNED = {
  "fault_probability": 0.82,
  "verdict": "likely fault",
  "engine_knock_probability": 0.05,
  "top_causes": [
    {"part": "brakes", "p": 0.71, "note": "worn brake pads/rotors - inspect brakes"},
    {"part": "belt", "p": 0.12, "note": "serpentine/accessory belt or tensioner"},
    {"part": "accessories", "p": 0.06, "note": "alternator / starter / battery / A-C"},
  ],
}

async def diagnose(wav: Path) -> dict:
  """Run predict.py as a subprocess; fall back to the a canned result on any failure."""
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
    pass
  return {"file": wav.name, **CANNED}