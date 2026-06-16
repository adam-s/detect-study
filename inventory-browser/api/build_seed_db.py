"""
Build data/napa_seed.db — napa.db scoped to ONLY the 5 seed vehicles, so 100% of what
the browser shows is the verified-correct seed-car data (no wholesale prices leak in
from the other 160 cars). Shared generic offers (base_vehicle=0) are kept because seed
cars fall back to them, and we re-priced the ones that surface.

Idempotent: rebuilds from napa.db every run.
"""
from __future__ import annotations
import shutil
import sqlite3
from pathlib import Path

SRC = Path(__file__).parent / "data" / "napa.db"
DST = Path(__file__).parent / "data" / "napa_seed.db"
SEED = [(2016, "Honda", "Civic"), (2014, "Ford", "F-150"), (2018, "Toyota", "Camry"),
        (2015, "Subaru", "Outback"), (2017, "Volkswagen", "Jetta")]


def main() -> None:
    shutil.copy(SRC, DST)
    c = sqlite3.connect(DST)
    bvs = [r[0] for t in SEED if (r := c.execute(
        "SELECT base_vehicle FROM vehicles WHERE year=? AND make=? AND model=?", t).fetchone())]
    ph = ",".join("?" * len(bvs))
    # keep: seed vehicles; their jobs/variants/parts; offers for seed cars OR generic (bv=0)
    c.execute(f"DELETE FROM vehicles WHERE base_vehicle NOT IN ({ph})", bvs)
    c.execute(f"DELETE FROM jobs WHERE base_vehicle NOT IN ({ph})", bvs)
    c.execute("DELETE FROM variants WHERE job_id NOT IN (SELECT job_id FROM jobs)")
    c.execute("DELETE FROM parts WHERE variant_id NOT IN (SELECT variant_id FROM variants)")
    c.execute(f"DELETE FROM part_offers WHERE base_vehicle NOT IN ({ph}) AND base_vehicle != 0", bvs)
    # drop generic offers that no longer attach to any surviving part_name (tidy)
    c.execute("DELETE FROM part_offers WHERE part_name NOT IN (SELECT DISTINCT part_name FROM parts)")
    c.commit()
    c.execute("VACUUM")
    for t in ("vehicles", "jobs", "variants", "parts", "part_offers"):
        print(f"  {t:12} {c.execute(f'SELECT COUNT(*) FROM {t}').fetchone()[0]}")
    c.close()
    print(f"built {DST}")


if __name__ == "__main__":
    main()
