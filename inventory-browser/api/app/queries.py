"""
The inventory SQL — every read the API serves, ported from the reference Express API
(server/src/index.ts). Pure SELECTs over the read-only napa.db.

A row of inventory = one (vehicle, part): the RepairPal price range for that part on
that vehicle, joined to the BEST NAPA and AutoZone offer — vehicle-specific fitment
(base_vehicle > 0) preferred over the generic keyword match (base_vehicle = 0).
"""
from __future__ import annotations
from typing import Any

from sqlalchemy import text
from sqlalchemy.engine import Connection


# best-offer correlated subqueries. ORDER BY base_vehicle DESC puts the vehicle-specific
# row (base_vehicle > 0) ahead of the generic keyword match (0); NAPA prefers a
# fitment-confirmed offer over the generic catalog one.
def _napa(col: str) -> str:
    return (
        f"(SELECT po.{col} FROM part_offers po "
        "WHERE po.part_name = iv.part_name AND po.source IN ('napa_fitment','napa') "
        "AND po.base_vehicle IN (iv.base_vehicle, 0) "
        "ORDER BY po.base_vehicle DESC, (po.source='napa_fitment') DESC LIMIT 1)"
    )


def _az(col: str) -> str:
    return (
        f"(SELECT po.{col} FROM part_offers po "
        "WHERE po.part_name = iv.part_name AND po.source = 'autozone' "
        "AND po.base_vehicle IN (iv.base_vehicle, 0) "
        "ORDER BY po.base_vehicle DESC LIMIT 1)"
    )


# base inventory rows (one per vehicle+part), materialized as a CTE.
INV_CTE = """
WITH inv AS (
  SELECT ve.base_vehicle, ve.year, ve.make, ve.model, p.part_name,
         MIN(j.category) AS category,
         MIN(p.price_low) AS rp_low, MAX(p.price_high) AS rp_high, MAX(p.quantity) AS qty
  FROM parts p
  JOIN variants v ON v.variant_id = p.variant_id
  JOIN jobs j ON j.job_id = v.job_id
  JOIN vehicles ve ON ve.base_vehicle = j.base_vehicle
  GROUP BY ve.base_vehicle, p.part_name
)
"""

_SORTS = {
    "part": "iv.part_name ASC",
    "vehicle": "iv.make, iv.model, iv.year",
    "rp_low": "iv.rp_low ASC",
    "rp_high": "iv.rp_high DESC",
    "napa": f"{_napa('price')} ASC",
    "az": f"{_az('price')} ASC",
}


def _where(f: dict, exclude: str | None = None) -> tuple[str, dict[str, Any]]:
    w: list[str] = []
    p: dict[str, Any] = {}
    if f.get("make") and exclude != "make":
        w.append("iv.make = :make"); p["make"] = f["make"]
    if f.get("model") and exclude != "model":
        w.append("iv.model = :model"); p["model"] = f["model"]
    if f.get("year") and exclude != "year":
        try:
            p["year"] = int(f["year"]); w.append("iv.year = :year")
        except (TypeError, ValueError):
            pass
    if f.get("category") and exclude != "category":
        w.append("iv.category = :category"); p["category"] = f["category"]
    if f.get("q"):
        p["kw"] = f"%{str(f['q']).strip()}%"
        w.append(
            "(iv.part_name LIKE :kw OR EXISTS (SELECT 1 FROM part_offers po "
            "WHERE po.part_name = iv.part_name AND (po.title LIKE :kw OR po.part_number LIKE :kw OR po.brand LIKE :kw)))"
        )
    if exclude != "source":
        if f.get("source") == "napa":
            w.append(f"{_napa('price')} IS NOT NULL")
        elif f.get("source") == "autozone":
            w.append(f"{_az('price')} IS NOT NULL")
    return ("WHERE " + " AND ".join(w)) if w else "", p


def inventory_rows(con: Connection, *, filters: dict, sort: str, page: int, limit: int) -> tuple[list[dict], int]:
    where, params = _where(filters)
    total = con.execute(text(f"{INV_CTE} SELECT COUNT(*) n FROM inv iv {where}"), params).scalar_one()
    order = _SORTS.get(sort) or _SORTS["vehicle"]
    rows = con.execute(text(f"""{INV_CTE}
        SELECT iv.base_vehicle, iv.year, iv.make, iv.model, iv.part_name, iv.category,
               iv.rp_low, iv.rp_high, iv.qty,
               {_napa('price')} AS napa_price, {_napa('part_number')} AS napa_part_number,
               {_napa('brand')} AS napa_brand, {_napa('base_vehicle')} AS napa_bv,
               {_az('price')} AS az_price, {_az('part_number')} AS az_part_number,
               {_az('brand')} AS az_brand, {_az('base_vehicle')} AS az_bv
        FROM inv iv {where}
        ORDER BY {order} LIMIT :limit OFFSET :offset
    """), {**params, "limit": limit, "offset": (page - 1) * limit})
    return [dict(r._mapping) for r in rows], total


def facets(con: Connection, filters: dict) -> dict[str, Any]:
    # each dimension lists only values that still return rows given the OTHER active
    # filters (true faceted search). `models` is scoped to the selected make.
    def facet(dim: str, col: str, order: str) -> list:
        where, params = _where(filters, exclude=dim)
        rows = con.execute(text(f"{INV_CTE} SELECT DISTINCT {col} v FROM inv iv {where} {order}"), params)
        return [r[0] for r in rows if r[0] is not None]

    def sources() -> list[str]:
        where, params = _where(filters, exclude="source")
        out = []
        for src, off in (("napa", _napa("price")), ("autozone", _az("price"))):
            clause = f"{where} AND {off} IS NOT NULL" if where else f"WHERE {off} IS NOT NULL"
            hit = con.execute(text(f"{INV_CTE} SELECT EXISTS(SELECT 1 FROM inv iv {clause}) e"), params).scalar_one()
            if hit:
                out.append(src)
        return out

    return {
        "makes": facet("make", "iv.make", "ORDER BY iv.make"),
        "years": facet("year", "iv.year", "ORDER BY iv.year DESC"),
        "categories": facet("category", "iv.category", "ORDER BY iv.category"),
        "models": facet("model", "iv.model", "ORDER BY iv.model") if filters.get("make") else [],
        "sources": sources(),
    }


def part_detail(con: Connection, base_vehicle: int, part_name: str) -> dict[str, Any] | None:
    vehicle = con.execute(text(
        "SELECT base_vehicle, year, make, model FROM vehicles WHERE base_vehicle = :bv"
    ), {"bv": base_vehicle}).mappings().first()
    if vehicle is None:
        return None

    estimate = [dict(r) for r in con.execute(text("""
        SELECT j.operation, j.category, v.position, v.labor_low, v.labor_high,
               v.total_low AS variant_total_low, v.total_high AS variant_total_high, v.footnotes,
               p.position AS part_position, p.quantity, p.price_low, p.price_high
        FROM parts p JOIN variants v ON v.variant_id = p.variant_id JOIN jobs j ON j.job_id = v.job_id
        WHERE j.base_vehicle = :bv AND p.part_name = :pn ORDER BY j.operation
    """), {"bv": base_vehicle, "pn": part_name}).mappings()]

    offers = [dict(r) for r in con.execute(text("""
        SELECT source, base_vehicle, product_id, part_number, brand, title, price, list_price,
               product_line, per_car_qty, universal, part_type, description, features,
               specification_attributes, url, match_confidence, match_status, image_file,
               (image IS NOT NULL) AS has_image
        FROM part_offers WHERE part_name = :pn AND base_vehicle IN (:bv, 0)
        ORDER BY (base_vehicle = :bv) DESC, source
    """), {"bv": base_vehicle, "pn": part_name}).mappings()]

    fits = con.execute(text("""
        SELECT COUNT(DISTINCT j.base_vehicle) n FROM parts p
        JOIN variants v ON v.variant_id = p.variant_id JOIN jobs j ON j.job_id = v.job_id
        WHERE p.part_name = :pn
    """), {"pn": part_name}).scalar_one()

    return {"vehicle": dict(vehicle), "part_name": part_name, "estimate": estimate,
            "offers": offers, "fits_vehicle_count": fits}


def offer_image(con: Connection, part_name: str, source: str, base_vehicle: int) -> bytes | None:
    row = con.execute(text(
        "SELECT image FROM part_offers WHERE part_name = :pn AND source = :src "
        "AND base_vehicle = :bv AND image IS NOT NULL"
    ), {"pn": part_name, "src": source, "bv": base_vehicle}).first()
    return row[0] if row else None
