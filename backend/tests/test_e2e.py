"""Integration e2e — hits a running backend on :8000. Skipped if it's down.

Run with the stack up (scripts/dev.sh).  The chat-turn test exercises the real
Qwen LLM, so it's marked `integration` and allowed to be slow.
"""
import json

import httpx
import pytest

BASE = "http://localhost:8000"


def _backend_up() -> bool:
  try:
    return httpx.get(f"{BASE}/health", timeout=2).status_code == 200
  except Exception:
    return False


pytestmark = pytest.mark.skipif(not _backend_up(), reason="backend not running on :8000")


def test_health():
  assert httpx.get(f"{BASE}/health", timeout=3).json() == {"ok": True}


def test_repair_orders_seeded():
  cars = httpx.get(f"{BASE}/repair-orders", timeout=5).json()
  assert len(cars) == 5
  assert cars[0]["vehicle"]["make"]  # nested vehicle present


def test_part_photo_served():
  r = httpx.get(f"{BASE}/parts/disc-brake-rotor.jpg", timeout=5)
  assert r.status_code == 200
  assert r.headers["content-type"].startswith("image/")


def test_recommendations_endpoint():
  recs = httpx.get(f"{BASE}/vehicles/1/recommendations", timeout=5).json()
  assert isinstance(recs, list) and recs  # Civic has recommendations


@pytest.mark.integration
def test_chat_session_produces_grounded_question():
  """session → turn streams a real question (proves graph workflow + Qwen end to end)."""
  sid = httpx.post(f"{BASE}/chat/sessions", json={"repair_order_id": 1}, timeout=10).json()["session_id"]
  text, choices = "", []
  # generous timeout: a cold Modal endpoint can take minutes to spin the 14B up
  with httpx.stream("POST", f"{BASE}/chat/{sid}/turn", json={}, timeout=360) as r:
    for line in r.iter_lines():
      if not line.startswith("data:"):
        continue
      a = json.loads(line[5:].strip())
      if a.get("type") == "token":
        text += a["text"]
      elif a.get("type") == "choices":
        choices = a["choices"]
  httpx.post(f"{BASE}/chat/{sid}/cancel", timeout=5)  # tidy up
  assert text.strip(), "agent produced no question text"
  assert choices, "question had no choices"
