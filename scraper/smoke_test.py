"""
Bounded LIVE smoke test — proves the sweep captures the data we actually need, on a
single (car, category) so it runs in a couple of minutes instead of the full sweep.

It exercises the two fields the audit found thin:
  1. NAPA  — a REAL PDP price on EVERY offer (not just the first), per the price-every-
     offer fix in sweep.py::_napa_prices.
  2. AutoZone — the marketing `description` (featuresAndBenefits) from the PDP, which the
     shelf omits (sweep's SWEEP_AZ_DETAILS path).

Hits live Cloudflare/DataDome via Camoufox, so it's headed on macOS by default. Run:
    .venv/bin/python smoke_test.py
Exits non-zero if either capture fails. Non-destructive: asserts on in-memory Offers,
writes nothing to the raw zone.
"""
from __future__ import annotations
import os
import sys

from camoufox_scraper import Browser, Vehicle, napa, autozone

HEADLESS = True if os.environ.get("SWEEP_HEADLESS") == "1" else "auto"
VEH = Vehicle(2016, "Honda", "Civic")
NAPA_QUERY, AZ_QUERY = "disc brake pad", "brake pads"
N = int(os.environ.get("SMOKE_ROWS", "3"))

fails: list[str] = []


def check(cond: bool, msg: str) -> None:
    print(f"  {'✓' if cond else '✗ FAIL'} {msg}", flush=True)
    if not cond:
        fails.append(msg)


print(f"=== SMOKE: {VEH.year} {VEH.make} {VEH.model} · NAPA '{NAPA_QUERY}' / AZ '{AZ_QUERY}' ===\n")

# ---- NAPA: fitment offers (HTTP) then a real PDP price on EVERY one --------------
print("[napa] resolving + fetching offers (HTTP)…", flush=True)
napa.resolve(VEH)
check(bool(VEH.application_id), f"napa resolved application_id={VEH.application_id}")
napa_offers = napa.offers(VEH, NAPA_QUERY, rows=N)
check(len(napa_offers) > 0, f"napa returned {len(napa_offers)} offers")
check(all(o.list_price is not None for o in napa_offers), "napa: list_price (genpt sale) on every offer")

print(f"[napa] pricing every offer via PDP ({len(napa_offers)} reads, under the IP clamp)…", flush=True)
with Browser(profile="napa", headless=HEADLESS) as b:
    for o in napa_offers:
        try:
            o.price = napa.price(b, o.pid)
        except Exception as e:
            print(f"    {o.part_number}: price error {e!r}", flush=True)
        print(f"    {o.part_number:<12} list={o.list_price} price={o.price}", flush=True)
priced = [o for o in napa_offers if o.price is not None]
check(len(priced) == len(napa_offers), f"napa: EVERY offer priced ({len(priced)}/{len(napa_offers)})")

# ---- AutoZone: shelf offers, batch price, PDP description ------------------------
print("\n[autozone] resolve + shelf offers + batch price + PDP description…", flush=True)
with Browser(warm=True, headless=HEADLESS) as b:
    autozone.resolve(b, VEH)
    check(bool(VEH.az_ids), f"autozone resolved az_ids={VEH.az_ids}")
    az_offers = autozone.offers(b, VEH, AZ_QUERY, rows=N)
    check(len(az_offers) > 0, f"autozone returned {len(az_offers)} offers")

    pmap = autozone.prices(b, [o.pid for o in az_offers if o.pid])
    for o in az_offers:
        pr = pmap.get(o.pid or "") or {}
        o.price = pr.get("retailPrice") or pr.get("totalPrice")
    check(all(o.price is not None for o in az_offers), "autozone: every offer priced (batch call)")

    for o in az_offers:
        det = autozone.details(b, o.url) if o.url else {}
        fb = det.get("featuresAndBenefits")
        if fb:
            o.description = "\n".join(fb) if isinstance(fb, list) else fb
        print(f"    {o.part_number:<12} price={o.price} desc={'yes' if o.description else 'NO'}", flush=True)
    check(any(o.description for o in az_offers), "autozone: description captured from PDP (featuresAndBenefits)")

print("\n" + "=" * 60)
print(f"SMOKE RESULT: {'ALL PASSED' if not fails else f'{len(fails)} FAILURE(S)'}")
for f in fails:
    print("  ✗", f)
sys.exit(1 if fails else 0)
