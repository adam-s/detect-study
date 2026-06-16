"""NAPA / RepairPal estimate reference data — loaded once, served typed.

The data is static reference material (not mutable app state), so it lives as JSON
assets under app/data/napa/ rather than in the database:
  - priority_ros.json  — per-RO RepairPal estimates (labor + itemized parts, low/high)
  - parts_index.json   — NAPA part identity per part name (brand, title, pid, image file)
  - parts_images/*.jpg — the part photos (served by main.py at /parts/<file>)
"""
import json
from functools import lru_cache
from pathlib import Path

from pydantic import BaseModel

_DATA = Path(__file__).resolve().parent / "data" / "napa"


class EstimatePart(BaseModel):
  part: str
  position: str
  quantity: int
  price_low: float
  price_high: float
  image: str | None = None        # filename under /parts/, e.g. "disc-brake-rotor.jpg"
  napa_title: str | None = None   # plain-English NAPA identity
  pid: str | None = None


class Estimate(BaseModel):
  operation: str
  labor_low: float
  labor_high: float
  total_low: float
  total_high: float
  parts: list[EstimatePart]


@lru_cache
def _load() -> tuple[dict, dict]:
  ros = {r["ro"]: r for r in json.loads((_DATA / "priority_ros.json").read_text())}
  idx = json.loads((_DATA / "parts_index.json").read_text())
  return ros, idx


def estimate_for(ro_number: str, operation: str | None = None) -> Estimate | None:
  """The RepairPal estimate for an RO's primary job (or a named operation), itemized
  with NAPA part identity + photo. Returns None if the RO has no estimate."""
  ros, idx = _load()
  ro = ros.get(ro_number)
  if not ro or not ro.get("jobs"):
    return None
  jobs = ro["jobs"]
  candidates = [j for j in jobs if j["operation"] == operation] if operation else jobs

  # pick the first job that actually has an itemizable estimate — many jobs (belt, oil,
  # diagnosis) are listed but carry no priced parts; skip those so the card is never empty.
  job = v = None
  for j in candidates:
    parted = [x for x in (j.get("variants") or []) if x.get("parts")]
    if parted:
      job = j
      v = max(parted, key=lambda x: len(x.get("parts", [])))  # most complete option
      break
  if job is None or v is None:
    return None

  parts: list[EstimatePart] = []
  for p in v.get("parts", []):
    meta = idx.get(p["part"], {})
    parts.append(EstimatePart(
      part=p["part"], position=p.get("position", ""), quantity=p["quantity"],
      price_low=p["price_low"], price_high=p["price_high"],
      image=meta.get("image_file"), napa_title=meta.get("napa_title"), pid=meta.get("pid"),
    ))

  labor_low = float(v.get("labor_low", 0.0))
  labor_high = float(v.get("labor_high", 0.0))
  # use RepairPal's own quoted total for the option (NOT the sum of NAPA-matched part
  # prices, which differ); fall back to a computed sum only if absent.
  total_low = float(v["total_low"]) if "total_low" in v else round(labor_low + sum(p.price_low * p.quantity for p in parts), 2)
  total_high = float(v["total_high"]) if "total_high" in v else round(labor_high + sum(p.price_high * p.quantity for p in parts), 2)
  return Estimate(
    operation=job["operation"], labor_low=labor_low, labor_high=labor_high,
    total_low=total_low, total_high=total_high, parts=parts,
  )
