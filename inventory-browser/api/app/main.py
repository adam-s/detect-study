"""
Inventory-browser API — a read-only window onto the complete parts datastore (napa.db).

Four endpoints, mirroring what the SPA needs (ported from the reference Express API):
  GET /api/parts        filtered/searched/paginated inventory rows (vehicle × part)
  GET /api/facets       context-aware makes / years / categories / models / sources
  GET /api/part         full detail for one (base_vehicle, part_name): estimate + every offer
  GET /api/offer-image  the resized product image (BLOB) for one offer
"""
from __future__ import annotations
from typing import Annotated

from fastapi import Depends, FastAPI, HTTPException, Query, Response
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.engine import Connection

from . import queries
from .db import DB_PATH, engine
from .schemas import Facets, PartDetail, PartsResponse, Sort, Source

app = FastAPI(title="inventory-browser-api")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://localhost:5182"],
    allow_methods=["*"],
    allow_headers=["*"],
)


def get_con() -> Connection:
    with engine.connect() as con:
        yield con


Con = Annotated[Connection, Depends(get_con)]


def _filters(make, model, year, category, source, q) -> dict:
    return {"make": make, "model": model, "year": year, "category": category, "source": source, "q": q}


@app.get("/health")
def health() -> dict[str, bool]:
    return {"ok": DB_PATH.exists()}


@app.get("/api/parts", response_model=PartsResponse)
def parts(
    con: Con,
    make: str | None = None,
    model: str | None = None,
    year: int | None = None,
    category: str | None = None,
    source: Source | None = None,
    q: str | None = None,
    sort: Sort = "vehicle",
    page: Annotated[int, Query(ge=1)] = 1,
    limit: Annotated[int, Query(ge=1, le=200)] = 50,
) -> PartsResponse:
    rows, total = queries.inventory_rows(
        con, filters=_filters(make, model, year, category, source, q), sort=sort, page=page, limit=limit,
    )
    return PartsResponse(total=total, page=page, limit=limit, rows=rows)


@app.get("/api/facets", response_model=Facets)
def facets(
    con: Con,
    make: str | None = None,
    model: str | None = None,
    year: int | None = None,
    category: str | None = None,
    source: Source | None = None,
    q: str | None = None,
) -> Facets:
    return Facets(**queries.facets(con, _filters(make, model, year, category, source, q)))


@app.get("/api/part", response_model=PartDetail)
def part(con: Con, base_vehicle: int, part_name: str) -> PartDetail:
    detail = queries.part_detail(con, base_vehicle, part_name)
    if detail is None:
        raise HTTPException(status_code=404, detail="vehicle not found")
    return PartDetail(**detail)


@app.get("/api/offer-image")
def offer_image(con: Con, part_name: str, source: str, base_vehicle: int = 0) -> Response:
    img = queries.offer_image(con, part_name, source, base_vehicle)
    if not img:
        raise HTTPException(status_code=404, detail="no image for this offer")
    return Response(content=img, media_type="image/jpeg", headers={"Cache-Control": "public, max-age=86400"})
