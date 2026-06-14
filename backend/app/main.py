import asyncio
import json
from collections.abc import AsyncGenerator
import shutil
from pathlib import Path

from fastapi import Depends, FastAPI, HTTPException, File, Form, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from .db import SessionLocal
from .models import Inspection, RepairOrder, Diagnosis, ChatSession
from .schemas import (RepairOrderOut, DiagnosisOut, TurnRequest, SessionRequest,
                      DueItemOut, RecommendationOut, RepairOrderSummary)
from .diagnose import diagnose
from .agent import Question
from .maintenance import load_state, load_recommendations
from .workflow import next_turn

UPLOAD_DIR = Path(__file__).resolve().parent / "uploads"
UPLOAD_DIR.mkdir(exist_ok=True)

app = FastAPI(title="detect-study-backend")

app.add_middleware(
  CORSMiddleware,
  allow_origins=["http://localhost:5173"],
  allow_methods=["*"],
  allow_headers=["*"],
)

# serve NAPA part photos for the recommendation card: GET /parts/<file>.jpg
app.mount(
  "/parts",
  StaticFiles(directory=Path(__file__).resolve().parent / "data" / "napa" / "parts_images"),
  name="parts",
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

@app.post("/chat/sessions")
async def create_session(req: SessionRequest, session: AsyncSession = Depends(get_session)):
  cs = ChatSession(repair_order_id=req.repair_order_id, state={})
  session.add(cs); await session.commit()
  return {"session_id": cs.id}

@app.post("/chat/{session_id}/turn")
async def chat_turn(session_id: int, req: TurnRequest, session: AsyncSession = Depends(get_session)):
  turn = await next_turn(session, session_id, req.answer)

  async def event_stream():
    text = turn.text if isinstance(turn, Question) else turn.summary
    for word in text.split():
      yield f"data: {json.dumps({'type': 'token', 'text': word + ' '})}\n\n"
      await asyncio.sleep(0.03)
    if isinstance(turn, Question):
      yield f"data: {json.dumps({'type': 'choices', 'choices': [c.model_dump() for c in turn.choices]})}\n\n"
    else:
      yield f"data: {json.dumps({'type': 'recommendation', **turn.model_dump()})}\n\n"
    yield 'data: {"type": "done"}\n\n'
  return StreamingResponse(event_stream(), media_type="text/event-stream")

@app.post("/chat/{session_id}/cancel")
async def cancel_chat(session_id: int, session: AsyncSession = Depends(get_session)):
  """Reset a chat session (on car switch). The in-flight agent stream is stopped by the
  client aborting its request; this clears the session's workflow state server-side."""
  cs = await session.get(ChatSession, session_id)
  if cs is not None:
    cs.state = {}
    await session.commit()
  return {"ok": True}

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

