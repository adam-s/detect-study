import os

from dotenv import load_dotenv
from fastapi import HTTPException
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

load_dotenv()

DATABASE_URL = os.environ["DATABASE_URL"]

engine = create_async_engine(DATABASE_URL, echo=False)

SessionLocal = async_sessionmaker(engine, expire_on_commit=False)


async def get_or_404(session: AsyncSession, model, pk, what: str):
  """Fetch a row by primary key or raise a clean 404 — the get-or-404 pattern, in one place."""
  obj = await session.get(model, pk)
  if obj is None:
    raise HTTPException(status_code=404, detail=f"{what} not found")
  return obj
