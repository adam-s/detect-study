"""
Re-price a specific list of NAPA product_ids (read from /tmp/reprice_missing.json) with
the real displayed PDP price, and write them into napa.db. Same throttle/headless policy
as reprice_seed.py. Merges results into /tmp/reprice.json so the final verify covers all.
"""
from __future__ import annotations
import json
import os
import sqlite3
import sys
import time
from pathlib import Path

from camoufox_scraper import Browser, napa

DB = Path("/Users/adamsohn/Projects/detect-study/inventory-browser/api/data/napa.db")
MASTER = Path("/tmp/reprice.json")
LIST = Path("/tmp/reprice_missing.json")
HEADLESS = False if os.environ.get("REPRICE_HEADED") == "1" else True
BATCH, COOLDOWN = 6, 120.0


def main() -> int:
    done = json.loads(MASTER.read_text()) if MASTER.exists() else {}
    todo = [pid for pid in json.loads(LIST.read_text()) if pid not in done]
    print(f"{len(todo)} SKUs to price · headless={HEADLESS}", flush=True)
    i = 0
    while i < len(todo):
        batch = todo[i:i + BATCH]; got = 0
        with Browser(profile="napa", headless=HEADLESS) as b:
            for pid in batch:
                try:
                    price = napa.price(b, pid)
                except Exception:
                    price = None
                if price is not None:
                    done[pid] = price; got += 1
                    print(f"    {pid:<14} -> retail=${price}", flush=True)
                else:
                    print(f"    {pid:<14} blocked", flush=True)
                time.sleep(1.5)
        MASTER.write_text(json.dumps(done))
        if i == 0 and got == 0:
            print("ABORT: headless blocked — retry with REPRICE_HEADED=1", flush=True); return 2
        i += BATCH
        if i < len(todo):
            print(f"  … cooldown {COOLDOWN:.0f}s", flush=True); time.sleep(COOLDOWN)

    con = sqlite3.connect(DB); n = 0
    for pid in json.loads(LIST.read_text()):
        if pid in done:
            n += con.execute("UPDATE part_offers SET price=? WHERE product_id=? AND source LIKE 'napa%'",
                             (done[pid], pid)).rowcount
    con.commit(); con.close()
    print(f"updated {n} offer rows", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
