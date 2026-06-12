from collections.abc import AsyncGenerator

from fastapi import Depends, FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from .db import SessionLocal
from .models import Inspection, RepairOrder
from .schemas import RepairOrderOut

app = FastAPI(title="detect-study-backend")

app.add_middleware(
  CORSMiddleware,
  allow_origins=["http://localhost:5173"],
  allow_methods=["*"],
  allow_headers=["*"],
)

async def get_session() -> AsyncGenerator[AsyncSession, None]:
  async with SessionLocal() as session:
    yield session

@app.get("/health")
def health() -> dict[str, bool]:
  return {"ok": True}

@app.get("/repair-orders/{ro_id}", response_model=RepairOrderOut)
async def get_repair_order(ro_id: int, session: AsyncSession = Depends(get_session)):
  stmt = (
    select(RepairOrder)
    .where(RepairOrder.id == ro_id)
    .options(
      selectinload(RepairOrder.vehicle),
      selectinload(RepairOrder.inspection).selectinload(Inspection.items),
    )
  )
  ro = (await session.execute(stmt)).scalar_one_or_none()
  if ro is None:
    raise HTTPException(status_code=404, detail="repair order not found")
  return ro