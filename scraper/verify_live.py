"""
PROOF 3 — live ground truth. Fetch prices FRESH from napaonline.com and autozone.com
(not from any stored file) and compare to what the API serves. This is the independent
check: if the dashboard says $185.99, the website must say $185.99 right now.
"""
from __future__ import annotations
import json
import sqlite3
import sys
import urllib.request
from pathlib import Path

from camoufox_scraper import Browser, Vehicle, napa, autozone

API = "http://127.0.0.1:8011"
DB = Path("/Users/adamsohn/Projects/detect-study/inventory-browser/api/data/napa_seed.db")
NAPA = "source IN ('napa_fitment','napa')"
ORD = "ORDER BY base_vehicle DESC,(source='napa_fitment') DESC"


def get(p):
    return json.load(urllib.request.urlopen(API + p))


def main() -> int:
    c = sqlite3.connect(f"file:{DB}?mode=ro", uri=True); c.row_factory = sqlite3.Row
    rows = get("/api/parts?make=Honda&model=Civic&year=2016&source=napa&limit=200")["rows"]
    # 5 NAPA SKUs the dashboard serves
    sample = []
    for row in rows[:60]:
        if row["napa_price"] is None:
            continue
        db = c.execute(f"SELECT product_id FROM part_offers WHERE part_name=? AND {NAPA} AND base_vehicle IN (?,0) {ORD} LIMIT 1",
                       (row["part_name"], row["base_vehicle"])).fetchone()
        if db and db["product_id"]:
            sample.append((db["product_id"], row["napa_price"], row["part_name"]))
        if len(sample) == 5:
            break

    print("=== NAPA: dashboard price vs LIVE napaonline.com ===")
    napa_ok = napa_tot = 0
    with Browser(profile="napa", headless=True) as b:
        for pid, served, name in sample:
            live = napa.price(b, pid)
            napa_tot += 1
            match = live is not None and abs(live - served) < 0.01
            napa_ok += match
            print(f"  {pid:<14} {name[:24]:<24} dash=${served}  live=${live}   {'MATCH' if match else 'DIFF/blocked'}")

    print("\n=== AutoZone: dashboard price vs LIVE autozone.com ===")
    az = get("/api/parts?make=Honda&model=Civic&year=2016&source=autozone&limit=50")["rows"]
    az_sample = []
    for row in az[:50]:
        if row["az_price"] is None:
            continue
        db = c.execute("SELECT product_id FROM part_offers WHERE part_name=? AND source='autozone' AND base_vehicle IN (?,0) ORDER BY base_vehicle DESC LIMIT 1",
                       (row["part_name"], row["base_vehicle"])).fetchone()
        if db and db["product_id"]:
            az_sample.append((db["product_id"], row["az_price"], row["part_name"]))
        if len(az_sample) == 3:
            break
    az_ok = az_tot = 0
    if az_sample:
        veh = Vehicle(2016, "Honda", "Civic")
        with Browser(warm=True, headless=True) as b:
            autozone.resolve(b, veh)
            pmap = autozone.prices(b, [s[0] for s in az_sample])
            for pid, served, name in az_sample:
                pr = pmap.get(str(pid)) or {}
                live = pr.get("retailPrice") or pr.get("totalPrice")
                az_tot += 1
                match = live is not None and abs(live - served) < 0.01
                az_ok += match
                print(f"  {pid:<10} {name[:24]:<24} dash=${served}  live=${live}   {'MATCH' if match else 'DIFF/blocked'}")
    else:
        print("  (no AutoZone offers for 2016 Civic to verify)")

    c.close()
    print(f"\nNAPA matched {napa_ok}/{napa_tot} · AutoZone matched {az_ok}/{az_tot}")
    # pass if everything we could fetch matched (blocked != mismatch, but we want matches)
    return 0 if (napa_ok == napa_tot and az_ok == az_tot and napa_tot > 0) else 1


if __name__ == "__main__":
    sys.exit(main())
