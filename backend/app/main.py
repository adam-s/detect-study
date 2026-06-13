import asyncio
import json
from collections.abc import AsyncGenerator
import shutil
from pathlib import Path

from fastapi import Depends, FastAPI, HTTPException, File, Form, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from .db import SessionLocal
from .models import Inspection, RepairOrder, Diagnosis
from .schemas import RepairOrderOut, DiagnosisOut, TurnRequest, DueItemOut, RecommendationOut, RepairOrderSummary
from .diagnose import diagnose
from .agent import agent
from .grounding import build_deps
from .maintenance import load_state, load_recommendations

UPLOAD_DIR = Path(__file__).resolve().parent / "uploads"
UPLOAD_DIR.mkdir(exist_ok=True)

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

@app.post("/sound/upload", response_model=DiagnosisOut)
async def upload_sound(
  repair_order_id: int = Form(...),
  file: UploadFile = File(...),
  session: AsyncSession = Depends(get_session),
):
  dest = UPLOAD_DIR / Path(file.filename or "clip.wav").name
  with dest.open("wb") as f:
    shutil.copyfileobj(file.file, f)
  result = await diagnose(dest)
  session.add(
    Diagnosis(
      repair_order_id=repair_order_id,
      filename=dest.name,
      fault_probability=result["fault_probability"],
      verdict=result["verdict"],
      engine_knock_probability=result["engine_knock_probability"],
      top_causes=result["top_causes"],
    )
  )
  await session.commit()
  return result

@app.post("/chat/turn")
async def chat_turn(req: TurnRequest, session: AsyncSession = Depends(get_session)):
  deps = await build_deps(session, req.repair_order_id)

  async def event_stream():
    result = await agent.run("Ask the single best next diagnostic question.", deps=deps)
    q = result.output
    # 1) stream the text word-by-word so the panel "types" it
    for word in q.text.split():
      yield f"data: {json.dumps({'type': 'token', 'text': word + ' '})}\n\n"
      await asyncio.sleep(0.04)
    # 2) then the choices, then a done marker
    yield f"data: {json.dumps({'type': 'choices', 'choices': [c.model_dump() for c in q.choices]})}\n\n"
    yield 'data: {"type": "done"}\n\n'

  return StreamingResponse(event_stream(), media_type="text/event-stream")

@app.get("/vehicles/{vehicle_id}/maintenance-state", response_model=list[DueItemOut])
async def maintenance_state(vehicle_id: int, session: AsyncSession = Depends(get_session)):
  return await load_state(session, vehicle_id)

@app.get("/vehicles/{vehicle_id}/recommendations", response_model=list[RecommendationOut])
async def recommendations(vehicle_id: int, session: AsyncSession = Depends(get_session)):
  return await load_recommendations(session, vehicle_id)

@app.get("/repair-orders", response_model=list[RepairOrderSummary])
async def list_repair_orders(session: AsyncSession = Depends(get_session)):
  stmt = select(RepairOrder).options(selectinload(RepairOrder.vehicle)).order_by(RepairOrder.id)
  return (await session.execute(stmt)).scalars().all()

