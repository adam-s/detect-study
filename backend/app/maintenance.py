from collections import defaultdict
from dataclasses import dataclass

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from .models import (Inspection, InspectionItem, MaintenanceInterval,
                    MaintenanceRecord, RepairOrder, Vehicle)

DUE_SOON_WINDOW = 1_000

@dataclass
class DueItem:
  job_category: str
  status: str
  last_mileage: int | None
  due_at_mileage: int | None
  miles_over: int

def compute_due(intervals, records, current_mileage:int) -> list[DueItem]:
  """Pure: (intervals, this car's records, its mileage) -> a due/overdue list. No DB."""
  by_cat: dict[str, list] = defaultdict(list)

  for r in records:
    by_cat[r.job_category.name].append(r)

  out: list[DueItem] = []
  for iv in intervals:
    cat = iv.job_category.name
    recs = by_cat.get(cat, [])
    if not recs:
      out.append(DueItem(cat, "never_done", None, None, 0))
      continue
    last = max(recs, key=lambda r: r.mileage)
    due_at = last.mileage + iv.mileage_interval
    miles_over = current_mileage - due_at
    if miles_over >= 0:
      status = "overdue"
    elif miles_over >= -DUE_SOON_WINDOW:
      status = "due_soon"
    else:
      status = "ok"
    out.append(DueItem(cat, status, last.mileage, due_at, max(miles_over, 0)))
  return out

@dataclass
class Recommendation:
  job: str
  reason: str
  severity: str

def recommend(due: list[DueItem], red_items: list[str]) -> list[Recommendation]:
  """Fuse the maintenance gap with the red inspection findings into one ranked list."""
  recs: list[Recommendation] = []
  for d in due:
    if d.status == "overdue":
      recs.append(Recommendation(d.job_category, f"{d.miles_over} mi past interval", "red"))
    elif d.status in ("due_soon", "never_done"):
      recs.append(Recommendation(d.job_category, f"maintenance {d.status}", "yellow"))
  for name in red_items:
    recs.append(Recommendation(name, "inspection flagged red", "red"))
  recs.sort(key=lambda r: 0 if r.severity == "red" else 1)
  return recs
  
async def load_state(session: AsyncSession, vehicle_id: int) -> list[DueItem]:
  """DB → compute_due. Loads the car (+ its history) and the global intervals."""
  vehicle = (
    await session.execute(
      select(Vehicle).where(Vehicle.id == vehicle_id).options(
        selectinload(Vehicle.maintenance).selectinload(MaintenanceRecord.job_category)
      )
    )
  ).scalar_one_or_none()
  if vehicle is None:
    raise HTTPException(status_code=404, detail="vehicle not found")
  intervals = (
    await session.execute(
      select(MaintenanceInterval).options(selectinload(MaintenanceInterval.job_category))
    )
  ).scalars().all()
  return compute_due(intervals, vehicle.maintenance, vehicle.mileage)

async def load_recommendations(session: AsyncSession, vehicle_id: int) -> list[Recommendation]:
  """The due list (reused) fused with this car's RED inspection items."""
  due = await load_state(session, vehicle_id);
  red = (
    await session.execute(
      select(InspectionItem.name)
        .join(Inspection).join(RepairOrder)
        .where(RepairOrder.vehicle_id == vehicle_id, InspectionItem.severity == "red")
    )
  ).scalars().all()
  return recommend(due, list(red))
  