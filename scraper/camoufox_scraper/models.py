"""Normalized data models."""
from __future__ import annotations
from dataclasses import dataclass, field
from typing import Optional, Any


@dataclass
class Vehicle:
    """Canonical vehicle + lazily-resolved per-source ids."""
    year: int
    make: str
    model: str
    base_vehicle: Optional[int] = None          # RepairPal EMU id
    application_id: Optional[str] = None         # NAPA "1_32_6_2016"
    napa_make: Optional[str] = None             # NAPA's catalog make/model strings (for fq)
    napa_model: Optional[str] = None
    az_ids: Optional[dict] = None                # AutoZone {makeId, modelId, vehicleTypeId}


@dataclass
class Part:
    name: str
    position: Optional[str] = None
    quantity: Optional[int] = None
    price_low: Optional[float] = None
    price_high: Optional[float] = None


@dataclass
class Estimate:
    """A RepairPal labor+parts estimate variant."""
    position: str
    labor_low: Optional[float] = None
    labor_high: Optional[float] = None
    total_low: Optional[float] = None
    total_high: Optional[float] = None
    parts: list[Part] = field(default_factory=list)


@dataclass
class Offer:
    """A normalized retailer offer for a part.

    `price` is the DISPLAYED price (NAPA PDP actualPrice / AZ retailPrice); `list_price`
    is the wholesale/with-core figure (NAPA genpt sale_price / AZ totalPrice). The full
    source payload is kept in `raw` so the raw zone loses nothing."""
    source: str
    part_name: Optional[str] = None
    part_number: Optional[str] = None
    pid: Optional[str] = None             # source product id (NAPA pid / AZ itemId)
    brand: Optional[str] = None
    title: Optional[str] = None
    description: Optional[str] = None     # marketing copy + feature bullets
    attributes: Optional[str] = None      # JSON-encoded spec attributes
    price: Optional[float] = None         # DISPLAYED price (PDP actualPrice / AZ retailPrice)
    list_price: Optional[float] = None    # wholesale (NAPA sale_price) / AZ totalPrice
    core_price: Optional[float] = None    # AZ core/deposit charge
    url: Optional[str] = None
    image_url: Optional[str] = None
    fitment: Optional[str] = None         # fitment level/label
    position: Optional[str] = None        # Front | Rear | All
    raw: Any = None
