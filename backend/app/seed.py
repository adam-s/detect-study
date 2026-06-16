import asyncio
from datetime import date
from .db import SessionLocal
from .models import (Base, Inspection, InspectionItem,JobCategory, 
                     MaintenanceInterval, MaintenanceRecord, RepairOrder, Vehicle)

CATEGORIES = {
    "Oil Change":        5_000,
    "Brake Service":    30_000,
    "Power Steering":   60_000,
    "Serpentine Belt":  70_000,
}

def seed_catalog(session) -> dict[str, JobCategory]:
    cats = {name: JobCategory(name=name) for name in CATEGORIES}        # name -> JobCategory
    for name, miles in CATEGORIES.items():
        cats[name].intervals.append(MaintenanceInterval(mileage_interval=miles))
        session.add(cats[name])
    return cats                                                         # so cars can reference them

def seed_civic(session, cats: dict[str, JobCategory]) -> None:
    civic = Vehicle(vin="1HGCV1F30JA000001", year=2016, make="Honda", model="Civic", mileage=98_000)
    RepairOrder(
        ro_number="RO-1001", vehicle=civic,
        customer_concern="grinding when braking", odometer=98_000,
        inspection=Inspection(items=[
            InspectionItem(group="Brakes", name="Front brake pads", severity="red", note="2mm remaining"),
            InspectionItem(group="Brakes", name="Rotors", severity="yellow", note="light scoring"),
        ]),
    )
    # history: brakes done long ago (→ overdue), oil recent (→ ok)
    civic.maintenance = [
        MaintenanceRecord(job_category=cats["Brake Service"], mileage=60_000, performed_at=date(2021, 5, 1)),
        MaintenanceRecord(job_category=cats["Oil Change"],    mileage=95_000, performed_at=date(2024, 9, 1)),
    ]
    session.add(civic)

def seed_f150(session, cats):
    truck = Vehicle(vin="1FTFW1EF0EF000002", year=2014, make="Ford", model="F-150", mileage=142_000)
    RepairOrder(ro_number="RO-1002", vehicle=truck,
        customer_concern="squeal on cold start", odometer=142_000,
        inspection=Inspection(items=[
            InspectionItem(group="Belts", name="Serpentine belt", severity="yellow", note="glazed"),
        ]),
    )
    # belt last done at 65k, interval 70k → due at 135k, now 142k → overdue by 7k
    truck.maintenance = [MaintenanceRecord(job_category=cats["Serpentine Belt"], mileage=65_000, performed_at=date(2019, 3, 1))]
    session.add(truck)

def seed_camry(session, cats):
    camry = Vehicle(vin="4T1BF1FK0JU000003", year=2018, make="Toyota", model="Camry", mileage=71_000)
    RepairOrder(ro_number="RO-1003", vehicle=camry,
        customer_concern="knocking under accel", odometer=71_000,
        inspection=Inspection(items=[]),                               # no reds yet — sound carries this one
    )
    # oil change overdue: last at 64k, interval 5k → due by 69k, now 71k
    camry.maintenance = [MaintenanceRecord(job_category=cats["Oil Change"], mileage=64_000, performed_at=date(2024, 1, 1))]
    session.add(camry)

def seed_outback(session, cats):
    car = Vehicle(vin="4S4BSANC0F0000004", year=2015, make="Subaru", model="Outback", mileage=120_000)
    RepairOrder(ro_number="RO-1004", vehicle=car,
        customer_concern="whine when turning", odometer=120_000,
        inspection=Inspection(items=[
            InspectionItem(group="Fluids", name="Power steering fluid", severity="yellow", note="low"),
        ]),
    )
    car.maintenance = [MaintenanceRecord(job_category=cats["Power Steering"], mileage=55_000, performed_at=date(2019, 6, 1))]
    session.add(car)

def seed_jetta(session, cats):
    jetta = Vehicle(vin="3VWLA7AJ0HM000005", year=2017, make="VW", model="Jetta", mileage=88_000)
    RepairOrder(ro_number="RO-1005", vehicle=jetta,
        customer_concern="tick at idle", odometer=88_000,
        inspection=Inspection(items=[
            InspectionItem(group="Fluids", name="Engine oil", severity="red", note="overdue, low"),
        ]),
    )
    # oil badly overdue: last at 70k, interval 5k → due 75k, now 88k
    jetta.maintenance = [MaintenanceRecord(job_category=cats["Oil Change"], mileage=70_000, performed_at=date(2023, 2, 1))]
    session.add(jetta)

async def main() -> None:
    async with SessionLocal() as session:
        # schema belongs to Alembic now — we only manage DATA. Wipe every table in
        # reverse FK order (children before parents) so the deletes never trip a
        # constraint. On SQLite an emptied table restarts its rowids at 1, so reseeds
        # stay deterministic (ids stay 1..5) without a Postgres-style sequence reset.
        for table in reversed(Base.metadata.sorted_tables):
            await session.execute(table.delete())
        cats = seed_catalog(session)
        for seed in (seed_civic, seed_f150, seed_camry, seed_outback, seed_jetta):
            seed(session, cats)
        await session.commit()
    print("seeded 5 cars + maintenance intervals/history")

if __name__ == "__main__":
    asyncio.run(main())