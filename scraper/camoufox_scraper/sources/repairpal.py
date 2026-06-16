"""
RepairPal EMU — labor + parts estimates. OPEN HTTP API (no anti-bot), so it uses
the plain-HTTP transport (JA4 doesn't matter here). Contract: napa/docs/API.md.
"""
from __future__ import annotations
import urllib.parse
from ..transport import http_json
from ..models import Vehicle, Estimate, Part

BASE = "https://repairpal.com/api/v1/emu/"
UA = ("Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/149.0.0.0 Safari/537.36")
ORIGIN = "https://www.napaonline.com"


def _get(path: str, params: dict | None = None, need_origin: bool = False):
    url = BASE + path
    if params:
        url += "?" + urllib.parse.urlencode(params)
    headers = {"User-Agent": UA, "Accept": "application/json"}
    if need_origin:
        headers["Origin"] = ORIGIN
    return http_json(url, headers=headers)["data"]


def years() -> list[int]:
    return [y["year"] for y in (_get("years") or [])]


def makes(year: int):
    return _get("makes", {"year": year}) or []


def basevehicles(year: int, make_id):
    d = _get("basevehicles", {"year": year, "make": make_id})
    return d if isinstance(d, list) else []


def _norm(s) -> str:
    return "".join(c for c in (s or "").lower() if c.isalnum())


def resolve(vehicle: Vehicle) -> Vehicle:
    """Fill vehicle.base_vehicle from (year, make, model). Alnum-normalized match
    so 'F-150'=='F150', 'Mercedes-Benz'=='Mercedes Benz'."""
    nmk, nmod = _norm(vehicle.make), _norm(vehicle.model)
    for mk in makes(vehicle.year):
        if _norm(mk.get("make_name")) == nmk:
            for bv in basevehicles(vehicle.year, mk["id"]):
                if _norm(bv.get("model_name")) == nmod:
                    vehicle.base_vehicle = bv["id"]
                    return vehicle
    return vehicle


def operations(base_vehicle: int):
    d = _get("operations", {"base_vehicle": base_vehicle})
    return d if isinstance(d, list) else []


def estimates(vehicle: Vehicle, operation: int, postcode: str = "90001") -> list[Estimate]:
    if vehicle.base_vehicle is None:
        resolve(vehicle)
    rep = _get("repairs", {"base_vehicle": vehicle.base_vehicle, "operation": operation, "postcode": postcode},
               need_origin=True)
    est = (rep or {}).get("estimates")
    if not est:
        return []
    out: list[Estimate] = []
    blocks = est.get("position_count") or {"All": {"estimate": est.get("estimate")}}
    for name, blk in blocks.items():
        e = blk.get("estimate") or {}
        parts = [Part(name=p.get("part"), position=p.get("position"), quantity=p.get("quantity"),
                      price_low=(p.get("total_price") or {}).get("low"),
                      price_high=(p.get("total_price") or {}).get("high"))
                 for p in (e.get("parts") or [])]
        out.append(Estimate(position=name,
                            labor_low=(e.get("labor") or {}).get("low"),
                            labor_high=(e.get("labor") or {}).get("high"),
                            total_low=(e.get("total") or {}).get("low"),
                            total_high=(e.get("total") or {}).get("high"),
                            parts=parts))
    return out
