import asyncio

from .db import SessionLocal, engine
from .models import Base, Inspection, InspectionItem, RepairOrder, Vehicle


async def main() -> None:
    # rebuild the schema from scratch (slice-only; Alembic replaces this in Phase 4)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
        await conn.run_sync(Base.metadata.create_all)

    async with SessionLocal() as session:
        civic = Vehicle(
            vin="1HGCV1F30JA000001", year=2016, make="Honda", model="Civic", mileage=98_000
        )
        ro = RepairOrder(
            ro_number="RO-1001",
            vehicle=civic,
            customer_concern="grinding when braking",
            odometer=98_000,
        )
        # building the object graph by ASSIGNMENT — SQLAlchemy wires the FKs for us:
        Inspection(
            repair_order=ro,
            items=[
                InspectionItem(group="Brakes", name="Front brake pads", severity="red", note="2mm remaining"),
                InspectionItem(group="Brakes", name="Rotors", severity="yellow", note="light scoring"),
                InspectionItem(group="Tires", name="Tread depth", severity="green", note="6/32"),
            ],
        )
        session.add(civic)          # adding the root cascades to ro + inspection + items
        await session.commit()
    print("seeded RO-1001 (2016 Honda Civic, red front brakes)")


if __name__ == "__main__":
    asyncio.run(main())