"""
PROOF 1 — data-layer audit of napa_seed.db against ground truth.

Ground truth = /tmp/reprice.json (prices captured LIVE from napaonline.com PDPs).
Asserts: exactly the 5 seed vehicles; every surfaced NAPA offer is either a live-verified
retail price or NULL (discontinued) — ZERO wholesale; and the audit is deterministic.
Exits non-zero on any failure. Run twice; output must be identical.
"""
from __future__ import annotations
import hashlib
import json
import sqlite3
import sys
from pathlib import Path

DB = Path(__file__).parent / "data" / "napa_seed.db"
TRUTH = json.load(open("/tmp/reprice.json"))   # product_id -> live retail price
SEED = {(2016, "Honda", "Civic"), (2014, "Ford", "F-150"), (2018, "Toyota", "Camry"),
        (2015, "Subaru", "Outback"), (2017, "Volkswagen", "Jetta")}
NAPA = "source IN ('napa_fitment','napa')"
ORD = "ORDER BY base_vehicle DESC,(source='napa_fitment') DESC"
fails: list[str] = []


def ok(cond: bool, msg: str) -> None:
    print(f"  {'PASS' if cond else 'FAIL'}  {msg}")
    if not cond:
        fails.append(msg)


def main() -> int:
    c = sqlite3.connect(f"file:{DB}?mode=ro", uri=True); c.row_factory = sqlite3.Row

    print("A. SCOPE — exactly the 5 seed vehicles")
    vehset = {(r["year"], r["make"], r["model"]) for r in c.execute("SELECT year,make,model FROM vehicles")}
    ok(vehset == SEED, f"vehicles == 5 seed cars (got {len(vehset)})")

    print("B. NAPA PRICE INTEGRITY — every surfaced offer is live-retail or NULL, never wholesale")
    bvs = [r[0] for r in c.execute("SELECT base_vehicle FROM vehicles")]
    surfaced = []  # (car, part, product_id, price)
    for bv in bvs:
        for cell in c.execute("""SELECT DISTINCT p.part_name pn FROM parts p
            JOIN variants v ON v.variant_id=p.variant_id JOIN jobs j ON j.job_id=v.job_id WHERE j.base_vehicle=?""", (bv,)):
            r = c.execute(f"SELECT product_id,price FROM part_offers WHERE part_name=? AND {NAPA} AND base_vehicle IN (?,0) {ORD} LIMIT 1", (cell["pn"], bv)).fetchone()
            if r and r["product_id"]:
                surfaced.append((bv, cell["pn"], r["product_id"], r["price"]))
    retail = [s for s in surfaced if s[3] is not None and s[2] in TRUTH and abs(s[3] - TRUTH[s[2]]) < 0.01]
    nullp = [s for s in surfaced if s[3] is None]
    wholesale = [s for s in surfaced if s not in retail and s not in nullp]
    print(f"     surfaced NAPA cells={len(surfaced)}  retail-verified={len(retail)}  null(discontinued)={len(nullp)}  wholesale={len(wholesale)}")
    ok(len(wholesale) == 0, "ZERO wholesale NAPA prices among surfaced offers")
    ok(len(retail) + len(nullp) == len(surfaced), "every surfaced NAPA cell is retail-verified or NULL")

    print("C. DB == GROUND TRUTH — stored price equals the live-captured value, exactly")
    mism = 0
    for pid, truth in TRUTH.items():
        for r in c.execute("SELECT price FROM part_offers WHERE product_id=? AND source LIKE 'napa%'", (pid,)):
            if r["price"] is not None and abs(r["price"] - truth) > 0.01:
                mism += 1
    ok(mism == 0, f"all stored prices for re-priced SKUs == live value (mismatches={mism})")

    print("D. DETERMINISM — content checksum (compare across the two runs)")
    rows = c.execute(f"SELECT source,part_number,price FROM part_offers ORDER BY offer_id").fetchall()
    h = hashlib.sha256("|".join(f"{r['source']},{r['part_number']},{r['price']}" for r in rows).encode()).hexdigest()
    print(f"     part_offers checksum = {h[:16]}")
    c.close()

    print(f"\nRESULT: {'ALL PASSED' if not fails else str(len(fails))+' FAILURE(S)'}")
    for f in fails:
        print("  x", f)
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
