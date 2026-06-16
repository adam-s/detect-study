"""End-to-end: RepairPal estimate (open HTTP) + AutoZone price (Firefox/DataDome)."""
from camoufox_scraper import Browser, Vehicle, repairpal, autozone

veh = Vehicle(year=2016, make="Honda", model="Civic")

# 1) open API — plain HTTP, JA4 irrelevant
repairpal.resolve(veh)
print("RepairPal base_vehicle:", veh.base_vehicle)
ops = repairpal.operations(veh.base_vehicle)
print("operations:", len(ops))

# 2) protected — real Firefox (fresh persona + warm), solves DataDome if served
with Browser(warm=True) as b:               # headless='virtual' on Linux, headed on mac
    autozone.resolve(b, veh)
    print("AutoZone ids:", veh.az_ids)
    offer = autozone.price(b, "/p/duralast-disc-brake-pad-set-d2081/1115958", sku="1115958")
    print("AutoZone offer:", offer)
