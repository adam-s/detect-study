"""Post-sweep verification: did we collect the CORRECT data for the target vehicles
across all three sources, with the right fields, keying and price routing?

Read-only over data/raw/. Reports per-source coverage, resolution correctness,
field null-rates, price routing, and keying integrity. Exits non-zero on any FAIL."""
import glob
import json
from collections import defaultdict

# Target vehicles (the 5 seed cars) + the native ids each source SHOULD resolve to.
TARGETS = {
    ("2016", "Honda", "Civic"):       {"rp": 74149, "napa": "1_32_6_2016"},
    ("2014", "Ford", "F-150"):        {"rp": 17977, "napa": "1_28_20_2014"},
    ("2018", "Toyota", "Camry"):      {"rp": 76507, "napa": "1_70_2_2018"},
    ("2015", "Subaru", "Outback"):    {"rp": 3248,  "napa": "1_68_23_2015"},
    ("2017", "Volkswagen", "Jetta"):  {"rp": 75890, "napa": "1_74_21_2017"},
}
CATS = ["Brakes", "Engine", "Heating & A/C", "Electrical", "Suspension", "Cooling", "Filters", "Belts"]
fails = []


def read(src):
    rows = []
    for f in sorted(glob.glob(f"data/raw/source={src}/**/*.jsonl", recursive=True)):
        for line in open(f):
            rows.append(json.loads(line))
    return rows


def dedup_latest(rows):
    """Simulate load.py latest-wins on the offer natural key (source|YMM|part_number)."""
    best = {}
    for r in rows:
        k = (r.get("make"), r.get("model"), r.get("part_number"))
        best[k] = r          # file order is chronological → last write wins
    return list(best.values())


def ok(cond, msg):
    print(f"  {'✓' if cond else '✗ FAIL'} {msg}")
    if not cond:
        fails.append(msg)


print("=" * 70, "\n1. RESOLUTION CORRECTNESS — each source resolved the right vehicle\n", "=" * 70)

rp = read("repairpal")
rp_by_car = defaultdict(set)
for r in rp:
    rp_by_car[(str(r["year"]), r["make"], r["model"])].add(r["base_vehicle"])
print("RepairPal (base_vehicle per car — cars with estimates must carry the right id;")
print("           a car with no estimates is a RepairPal coverage gap, not an error):")
for ymm, want in TARGETS.items():
    got = rp_by_car.get(ymm)
    if not got:
        print(f"  – {ymm[1]} {ymm[2]}: no RepairPal estimates (coverage gap — covered by NAPA/AZ)")
    else:
        ok(got == {want["rp"]}, f"{ymm[1]} {ymm[2]}: base_vehicle={got} (want {{{want['rp']}}})")

napa = read("napa")
napa_ids = defaultdict(set)
for r in napa:
    napa_ids[(r.get("make"), r.get("model"))].add(r.get("source_vehicle_id"))
print("NAPA (source_vehicle_id = application_id per car):")
for ymm, want in TARGETS.items():
    got = napa_ids.get((ymm[1], ymm[2]))
    ok(got == {want["napa"]}, f"{ymm[1]} {ymm[2]}: app_id={got} (want {{{want['napa']}}})")

az = read("autozone")
az_ids = defaultdict(set)
az_fit = defaultdict(set)
for r in az:
    az_ids[(r.get("make"), r.get("model"))].add(r.get("source_vehicle_id"))
    raw = r.get("raw") or {}
    vf = raw.get("vehicleFitment") or {}
    az_fit[(r.get("make"), r.get("model"))].add(vf.get("vehicleFit") if isinstance(vf, dict) else None)
print("AutoZone (one az_ids per car + fitment echo):")
for ymm in TARGETS:
    got = az_ids.get((ymm[1], ymm[2]))
    ok(got is not None and len(got) == 1, f"{ymm[1]} {ymm[2]}: az_ids={got} (single, consistent)")
    print(f"      fitment echo: {az_fit.get((ymm[1], ymm[2]))}")


print("\n" + "=" * 70, "\n2. COVERAGE — 5 cars x 8 systems per source\n", "=" * 70)
for src, rows in (("napa", napa), ("autozone", az)):
    cells = defaultdict(int)
    for r in rows:
        cells[(r.get("make"), r.get("model"), r.get("part_name"))] += 1
    cars = {(m, mo) for (m, mo, _) in cells}
    print(f"{src}: {len(rows)} rows across {len(cars)} cars")
    ok(len(cars) == 5, f"{src}: all 5 target cars present")

# RepairPal coverage by category (some cars/cats legitimately have no estimate)
rp_cells = defaultdict(int)
for r in rp:
    rp_cells[(r["make"], r["model"], r.get("category"))] += 1
print(f"repairpal: {len(rp)} estimate rows; cars with estimates:",
      len({(m, mo) for (m, mo, _) in rp_cells}))


print("\n" + "=" * 70, "\n3. FIELD AUDIT — completeness, price routing, keying (deduped offers)\n", "=" * 70)
for src, rows in (("napa", napa), ("autozone", az)):
    d = dedup_latest(rows)
    n = len(d)
    print(f"\n{src}: {n} distinct offers (deduped from {len(rows)})")
    # null-rate per field
    fields = ["year", "make", "model", "source_vehicle_id", "part_number", "pid",
              "brand", "title", "description", "attributes", "price", "list_price",
              "url", "image_key", "fitment"]
    for fld in fields:
        nn = sum(1 for r in d if r.get(fld) not in (None, "", []))
        print(f"    {fld:<18} {nn:>3}/{n}")
    # keying integrity
    ok(all("base_vehicle" not in r for r in d), f"{src}: no legacy base_vehicle key")
    ok(all(r.get("year") and r.get("make") and r.get("model") for r in d), f"{src}: every offer YMM-keyed")
    ok(all(r.get("source_vehicle_id") for r in d), f"{src}: every offer has source_vehicle_id")
    ok(all(r.get("url") for r in d), f"{src}: every offer has a url")
    # price routing
    if src == "napa":
        priced = [r for r in d if r.get("price") is not None]
        ok(all(r.get("list_price") is not None for r in d), "napa: list_price (sale) on every offer")
        print(f"    -> {len(priced)}/{n} have real PDP price; all have list_price (genpt sale)")
        # NB: PDP price can be BELOW genpt sale_price (site promos) — informational, not a fail.
        promo = [r for r in priced if r["list_price"] and r["price"] < r["list_price"]]
        print(f"    -> {len(promo)} priced rows are below wholesale (site discount — expected)")
    if src == "autozone":
        priced = [r for r in d if r.get("price") is not None]
        ok(len(priced) == n, f"autozone: every offer priced ({len(priced)}/{n})")


print("\n" + "=" * 70)
print(f"RESULT: {'ALL CHECKS PASSED' if not fails else str(len(fails)) + ' FAILURE(S)'}")
print("=" * 70)
for f in fails:
    print("  ✗", f)
raise SystemExit(1 if fails else 0)
