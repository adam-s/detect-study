"""NAPA / RepairPal estimate lookup — pure, reads the JSON assets, no DB/LLM."""
from app.estimates import Estimate, estimate_for

ALL_ROS = ["RO-1001", "RO-1002", "RO-1003", "RO-1004", "RO-1005"]


def test_civic_itemized_with_napa_identity():
  e = estimate_for("RO-1001")
  assert isinstance(e, Estimate)
  assert e.operation == "Brake Pad and Rotor Replacement"
  assert len(e.parts) >= 4
  assert e.total_low <= e.total_high
  # parts carry NAPA identity + a photo file
  pads = next(p for p in e.parts if p.part == "Disc Brake Pad Set")
  assert pads.image and pads.image.endswith(".jpg")
  assert pads.napa_title


def test_falls_back_past_labor_only_jobs():
  # RO-1002's first jobs (Serpentine Belt, Oil Change) are labor-only → must skip to a parted job
  e = estimate_for("RO-1002")
  assert e is not None
  assert len(e.parts) >= 1


def test_every_ro_resolves_cleanly():
  # each RO either has a coherent itemized estimate or cleanly None (labor-only) — never broken
  for ro in ALL_ROS:
    e = estimate_for(ro)
    assert e is None or (e.parts and e.total_low <= e.total_high and e.labor_low <= e.labor_high)


def test_unknown_ro_is_none():
  assert estimate_for("RO-9999") is None
