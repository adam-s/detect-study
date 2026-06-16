"""
The API contract — Pydantic models shared by every endpoint, ported from the reference
inventory-browser's zod contract so the proven web UI maps onto it 1:1.

Inventory grain is (vehicle × RepairPal part): one row per car per generic part, with
the RepairPal price range next to the BEST NAPA and AutoZone offer (vehicle-specific
fitment preferred over the generic keyword match).
"""
from __future__ import annotations
from typing import Literal

from pydantic import BaseModel

Source = Literal["napa", "autozone"]
Sort = Literal["vehicle", "part", "rp_low", "rp_high", "napa", "az"]


class InventoryRow(BaseModel):
    base_vehicle: int
    year: int
    make: str
    model: str
    part_name: str
    category: str | None
    rp_low: float | None
    rp_high: float | None
    qty: int | None
    napa_price: float | None
    napa_part_number: str | None
    napa_brand: str | None
    napa_bv: int | None
    az_price: float | None
    az_part_number: str | None
    az_brand: str | None
    az_bv: int | None


class PartsResponse(BaseModel):
    total: int
    page: int
    limit: int
    rows: list[InventoryRow]


class Facets(BaseModel):
    makes: list[str]
    years: list[int]
    categories: list[str]
    models: list[str]
    sources: list[str]


class Vehicle(BaseModel):
    base_vehicle: int
    year: int
    make: str
    model: str


class Offer(BaseModel):
    source: str
    base_vehicle: int
    product_id: str | None
    part_number: str | None
    brand: str | None
    title: str | None
    price: float | None
    list_price: float | None
    product_line: str | None
    per_car_qty: str | None
    universal: str | None
    part_type: str | None
    description: str | None
    features: str | None
    specification_attributes: str | None
    url: str | None
    match_confidence: float | None
    match_status: str | None
    image_file: str | None
    has_image: bool


class EstimateLine(BaseModel):
    operation: str
    category: str | None
    position: str | None
    labor_low: float | None
    labor_high: float | None
    variant_total_low: float | None
    variant_total_high: float | None
    footnotes: str | None
    part_position: str | None
    quantity: int | None
    price_low: float | None
    price_high: float | None


class PartDetail(BaseModel):
    vehicle: Vehicle
    part_name: str
    estimate: list[EstimateLine]
    offers: list[Offer]
    fits_vehicle_count: int
