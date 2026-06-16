"""
PROOF 2b — the running API faithfully serves the DB (no drift), and every NAPA price it
serves is a live-verified retail value (never wholesale). Recomputes the best-offer price
straight from the DB and compares to the API response for EVERY seed-car row.
"""
from __future__ import annotations
import json
import sqlite3
import sys
import urllib.request
from pathlib import Path

API = "http://127.0.0.1:8011"
DB = Path(__file__).parent / "data" / "napa_seed.db"
TRUTH = json.load(open("/tmp/reprice.json"))
NAPA = "source IN ('napa_fitment','napa')"
ORD = "ORDER BY base_vehicle DESC,(source='napa_fitment') DESC"
fails = []


def get(path):
    return json.load(urllib.request.urlopen(API + path))


def main() -> int:
    c = sqlite3.connect(f"file:{DB}?mode=ro", uri=True); c.row_factory = sqlite3.Row
    rows, page = [], 1
    while True:
        r = get(f"/api/parts?limit=200&page={page}")
        rows += r["rows"]
        if page * 200 >= r["total"]:
            break
        page += 1
    print(f"  API served {len(rows)} inventory rows (total={r['total']})")

    drift = wholesale = 0
    for row in rows:
        served = row["napa_price"]
        db = c.execute(f"SELECT price,product_id FROM part_offers WHERE part_name=? AND {NAPA} AND base_vehicle IN (?,0) {ORD} LIMIT 1",
                       (row["part_name"], row["base_vehicle"])).fetchone()
        expect = db["price"] if db else None
        if (served is None) != (expect is None) or (served is not None and abs(served - expect) > 0.01):
            drift += 1
            if drift <= 5:
                print(f"     DRIFT {row['part_name'][:26]} bv={row['base_vehicle']} api={served} db={expect}")
        # served napa price must be a live-verified retail value
        if served is not None and db and db["product_id"] not in TRUTH:
            wholesale += 1
            if wholesale <= 5:
                print(f"     NON-TRUTH {row['part_name'][:26]} pid={db['product_id']} ${served}")

    print(f"  API vs DB drift: {drift}/{len(rows)}")
    print(f"  served NAPA prices NOT in live ground truth: {wholesale}")
    if drift: fails.append("api drifts from db")
    if wholesale: fails.append("served a non-ground-truth napa price")
    c.close()
    print(f"\nRESULT: {'ALL PASSED' if not fails else str(len(fails))+' FAILURE(S)'}")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
