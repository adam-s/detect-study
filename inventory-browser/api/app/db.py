"""
Read-only connection to the parts datastore (napa.db) — the complete, 100%-priced
NAPA / RepairPal / AutoZone dataset (165 vehicles, ~2.3k priced offers) built by the
reference scraper. We never write: the file is opened mode=ro so a stray write errors.

Default path is the copy bundled under api/data/napa.db. Point elsewhere with
NAPA_DB=/path/to/napa.db (e.g. ../../detect-mech-issues/napa/napa.db to read it live).
"""
from __future__ import annotations
import os
import sqlite3
from pathlib import Path

from sqlalchemy import create_engine
from sqlalchemy.engine import Engine

# Default to the SEED-SCOPED, fully price-verified DB (5 cars, 0 wholesale prices).
# Override with NAPA_DB=… (e.g. data/napa.db for the full 165-car catalog).
_DEFAULT = Path(__file__).resolve().parent.parent / "data" / "napa_seed.db"
DB_PATH = Path(os.environ.get("NAPA_DB", _DEFAULT)).resolve()


def _connect() -> sqlite3.Connection:
    # uri=True + mode=ro: open the existing file read-only (fails if missing — we never create it).
    con = sqlite3.connect(f"file:{DB_PATH}?mode=ro", uri=True, check_same_thread=False)
    con.row_factory = sqlite3.Row
    return con


# A single shared read-only engine; routes run in a threadpool, and SQLite read-only
# connections are safe to share across threads here.
engine: Engine = create_engine("sqlite://", creator=_connect, poolclass=None)
