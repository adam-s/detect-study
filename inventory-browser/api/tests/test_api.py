"""
API tests over the real napa.db — the contract (response shapes) and the inventory SQL
(filtering, context-aware facets, the vehicle×part join). Run: uv run pytest.
Skips cleanly if the DB isn't present (copy napa.db into api/data/ first).
"""
from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from app.db import DB_PATH
from app.main import app

pytestmark = pytest.mark.skipif(not DB_PATH.exists(), reason="napa.db not present")

client = TestClient(app)


def test_health():
    assert client.get("/health").json() == {"ok": True}


def test_facets_shape():
    f = client.get("/api/facets").json()
    assert set(f) == {"makes", "years", "categories", "models", "sources"}
    assert f["makes"] and all(isinstance(m, str) for m in f["makes"])
    assert f["models"] == []  # no make selected -> empty (pick a make first)
    assert set(f["sources"]) <= {"napa", "autozone"}


def test_facets_context_aware():
    make = client.get("/api/facets").json()["makes"][0]
    f = client.get("/api/facets", params={"make": make}).json()
    assert f["models"], "selecting a make should populate its models"
    # every inventory row for that make is indeed that make
    rows = client.get("/api/parts", params={"make": make, "limit": 50}).json()["rows"]
    assert all(r["make"] == make for r in rows)


def test_parts_default_page():
    r = client.get("/api/parts").json()
    assert {"rows", "total", "page", "limit"} <= set(r)
    assert r["total"] >= len(r["rows"]) > 0
    row = r["rows"][0]
    assert {"base_vehicle", "part_name", "napa_price", "az_price", "rp_low"} <= set(row)


def test_parts_filter_narrows():
    everything = client.get("/api/parts", params={"limit": 1}).json()["total"]
    make = client.get("/api/facets").json()["makes"][0]
    one = client.get("/api/parts", params={"make": make, "limit": 1}).json()["total"]
    assert 0 < one <= everything


def test_parts_search():
    r = client.get("/api/parts", params={"q": "brake", "limit": 20}).json()
    assert r["total"] > 0


def test_part_detail_join():
    row = client.get("/api/parts").json()["rows"][0]
    d = client.get("/api/part", params={"base_vehicle": row["base_vehicle"], "part_name": row["part_name"]}).json()
    assert d["vehicle"]["base_vehicle"] == row["base_vehicle"]
    assert d["part_name"] == row["part_name"]
    assert d["fits_vehicle_count"] >= 1
    assert isinstance(d["offers"], list) and isinstance(d["estimate"], list)


def test_part_detail_404():
    assert client.get("/api/part", params={"base_vehicle": 99999999, "part_name": "Nope"}).status_code == 404


def test_offer_image_or_404():
    # find a priced offer with an image and confirm the route returns it or a clean 404
    row = next((r for r in client.get("/api/parts", params={"source": "autozone", "limit": 50}).json()["rows"]
                if r["az_price"] is not None), None)
    if row is None:
        pytest.skip("no autozone-priced row in this slice")
    d = client.get("/api/part", params={"base_vehicle": row["base_vehicle"], "part_name": row["part_name"]}).json()
    offer = next((o for o in d["offers"] if o["has_image"]), None)
    if offer is None:
        pytest.skip("no offer with an image in this slice")
    r = client.get("/api/offer-image", params={"part_name": row["part_name"], "source": offer["source"], "base_vehicle": offer["base_vehicle"]})
    assert r.status_code == 200 and r.headers["content-type"].startswith("image/")
