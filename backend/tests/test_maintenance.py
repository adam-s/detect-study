"""Pure maintenance logic — no DB, no LLM. The 'reshape a data structure' core."""
from types import SimpleNamespace as NS

from app.maintenance import DueItem, Recommendation, compute_due, recommend


def _iv(name, miles):
  return NS(job_category=NS(name=name), mileage_interval=miles)


def _rec(name, miles):
  return NS(job_category=NS(name=name), mileage=miles)


def test_overdue_computes_miles_over():
  # last at 64k, interval 5k → due at 69k, now 71k → overdue by 2000
  out = compute_due([_iv("Oil Change", 5_000)], [_rec("Oil Change", 64_000)], 71_000)
  assert len(out) == 1
  d = out[0]
  assert d.status == "overdue"
  assert d.due_at_mileage == 69_000
  assert d.miles_over == 2_000


def test_never_done_when_no_record():
  out = compute_due([_iv("Brake Service", 30_000)], [], 50_000)
  assert out[0].status == "never_done"
  assert out[0].last_mileage is None
  assert out[0].miles_over == 0


def test_ok_vs_due_soon_window():
  # interval 5k, last 95k → due at 100k
  assert compute_due([_iv("Oil", 5_000)], [_rec("Oil", 95_000)], 98_000)[0].status == "ok"        # -2000 → ok
  assert compute_due([_iv("Oil", 5_000)], [_rec("Oil", 95_000)], 99_500)[0].status == "due_soon"  # -500 → soon


def test_latest_record_wins():
  # two oil changes; the higher-mileage one is "latest"
  recs = [_rec("Oil", 40_000), _rec("Oil", 95_000)]
  out = compute_due([_iv("Oil", 5_000)], recs, 98_000)
  assert out[0].last_mileage == 95_000


def test_recommend_ranks_red_first():
  due = [
    DueItem("Brake Service", "overdue", 60_000, 90_000, 8_000),  # red
    DueItem("Oil Change", "never_done", None, None, 0),          # yellow
  ]
  recs = recommend(due, ["Front brake pads"])  # red inspection item
  assert [r.severity for r in recs][0] == "red"               # red sorted first
  assert all(isinstance(r, Recommendation) for r in recs)
  assert any(r.job == "Front brake pads" and r.severity == "red" for r in recs)
  assert any(r.job == "Oil Change" and r.severity == "yellow" for r in recs)
