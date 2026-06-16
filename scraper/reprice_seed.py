"""
Re-price the seed-car NAPA offers in napa.db with the REAL displayed PDP price
(actualPrice), replacing the wholesale genpt sale_price the dataset shipped with.

Proven-needed: 6/6 sampled SKUs stored wholesale (15-48% below the live retail price).
Price is per-SKU, so each unique product_id is read ONCE and propagated to every offer
row that shares it.

Headless by default (no window to interrupt you). If NAPA's Cloudflare blocks headless,
the first batch returns all-None and we ABORT early with a message — then retry off-screen.
Resumable: progress is written to /tmp/reprice.json; re-run to continue.

Run:  .venv/bin/python reprice_seed.py
"""
from __future__ import annotations
import json
import os
import sqlite3
import sys
import time
from pathlib import Path

from camoufox_scraper import Browser, napa

DB = Path(os.environ.get("NAPA_DB",
    "/Users/adamsohn/Projects/detect-study/inventory-browser/api/data/napa.db"))
PROGRESS = Path("/tmp/reprice.json")
HEADLESS = False if os.environ.get("REPRICE_HEADED") == "1" else True
BATCH = 6
COOLDOWN = 120.0
SEED = [(2016, "Honda", "Civic"), (2014, "Ford", "F-150"), (2018, "Toyota", "Camry"),
        (2015, "Subaru", "Outback"), (2017, "Volkswagen", "Jetta")]


def seed_pids() -> list[dict]:
    con = sqlite3.connect(f"file:{DB}?mode=ro", uri=True); con.row_factory = sqlite3.Row
    bvs = [r[0] for r in con.execute(
        "SELECT base_vehicle FROM vehicles WHERE (year,make,model) IN (%s)" %
        ",".join("(?,?,?)" for _ in SEED), [x for t in SEED for x in t])]
    ph = ",".join("?" * len(bvs))
    rows = con.execute(
        f"SELECT DISTINCT product_id, part_number, price FROM part_offers "
        f"WHERE base_vehicle IN ({ph}) AND source LIKE 'napa%' AND product_id IS NOT NULL", bvs).fetchall()
    con.close()
    return [dict(r) for r in rows]


def main() -> int:
    pids = seed_pids()
    done = json.loads(PROGRESS.read_text()) if PROGRESS.exists() else {}
    todo = [p for p in pids if p["product_id"] not in done]
    print(f"napa.db: {DB}")
    print(f"{len(pids)} unique seed-car NAPA SKUs · {len(done)} already done · {len(todo)} to price "
          f"· headless={HEADLESS}", flush=True)

    i = 0
    while i < len(todo):
        batch = todo[i:i + BATCH]
        got = 0
        with Browser(profile="napa", headless=HEADLESS) as b:
            for p in batch:
                pid = p["product_id"]
                try:
                    price = napa.price(b, pid)
                except Exception as e:
                    price = None
                    print(f"    {pid:<14} ERROR {e!r}", flush=True)
                if price is not None:
                    done[pid] = price; got += 1
                    print(f"    {pid:<14} wholesale=${p['price']}  ->  retail=${price}", flush=True)
                else:
                    print(f"    {pid:<14} blocked", flush=True)
                time.sleep(1.5)
        PROGRESS.write_text(json.dumps(done))
        # headless-blocked guard: first batch produced nothing -> bail early
        if i == 0 and got == 0:
            print("\nABORT: first batch returned no prices — Cloudflare is blocking headless.\n"
                  "Re-run off-screen with:  REPRICE_HEADED=1 .venv/bin/python reprice_seed.py", flush=True)
            return 2
        i += BATCH
        if i < len(todo):
            print(f"  … {len(done)}/{len(pids)} priced · cooldown {COOLDOWN:.0f}s", flush=True)
            time.sleep(COOLDOWN)

    # ---- write the real prices back into napa.db (per product_id) ----
    print(f"\nwriting {len(done)} retail prices into napa.db …", flush=True)
    con = sqlite3.connect(DB)
    n = 0
    for pid, price in done.items():
        cur = con.execute("UPDATE part_offers SET price=? WHERE product_id=? AND source LIKE 'napa%'", (price, pid))
        n += cur.rowcount
    con.commit(); con.close()
    print(f"updated {n} offer rows from {len(done)} unique SKUs", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
