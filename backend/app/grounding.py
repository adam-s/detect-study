from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from .agent import Deps
from .models import Diagnosis, Inspection, InspectionItem, RepairOrder

async def build_deps(session: AsyncSession, ro_id: int) -> Deps:
  """Load the RO + its latest diagnosis + red findings, and assemble the agent's grounding."""
  ro = await session.get(RepairOrder, ro_id)
  if ro is None:
    raise HTTPException(status_code=404, detail="repair order not found")
  diag = (
    await session.execute(
      select(Diagnosis)
        .where(Diagnosis.repair_order_id == ro_id)
        .order_by(Diagnosis.id.desc())
    )
  ).scalars().first()
  red = (
    await session.execute(
      select(InspectionItem.name)
        .join(Inspection)
        .where(Inspection.repair_order_id == ro_id, InspectionItem.severity == "red")
    )
  ).scalars().all()
  return Deps(
    concern=ro.customer_concern,
    # pull straight from the Phase-2 Diagnosis row; sane defaults if no sound clip yet
    verdict=diag.verdict if diag else "no sound analysis yet",
    fault_probability=diag.fault_probability if diag else 0.0,
    top_cause=(diag.top_causes[0]["part"] if diag and diag.top_causes else "unknown"),
    red_items=list(red),
  )