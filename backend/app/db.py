import os

from dotenv import load_dotenv
from fastapi import HTTPException
from sqlalchemy import event
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

load_dotenv()

DATABASE_URL = os.environ["DATABASE_URL"]

engine = create_async_engine(DATABASE_URL, echo=False)

# SQLite ships with foreign-key enforcement OFF per connection — turn it on (so our
# FK constraints actually bite), and use WAL so readers don't block the writer.
if engine.dialect.name == "sqlite":
  @event.listens_for(engine.sync_engine, "connect")
  def _sqlite_pragmas(dbapi_conn, _record):
    cur = dbapi_conn.cursor()
    cur.execute("PRAGMA foreign_keys=ON")
    cur.execute("PRAGMA journal_mode=WAL")
    cur.close()

SessionLocal = async_sessionmaker(engine, expire_on_commit=False)


async def get_or_404(session: AsyncSession, model, pk, what: str):
  """Fetch a row by primary key or raise a clean 404 — the get-or-404 pattern, in one place."""
  obj = await session.get(model, pk)
  if obj is None:
    raise HTTPException(status_code=404, detail=f"{what} not found")
  return obj
