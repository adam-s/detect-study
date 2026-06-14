"""SQLAlchemy ORM models — the database spine of the backend.

Every table here is reverse-engineered from the data that flows into the real
Detect Auto extension (see docs/plan/01-DATA-CONTRACT.md), not invented. The models
fall into four clusters:

  • Repair-order spine   Vehicle → RepairOrder → Inspection → InspectionItem
                         (what the shop is looking at: a car, its work order, and
                         the multi-point inspection findings on that order)
  • Diagnosis            the sound model's output, pinned to a repair order
  • Maintenance          JobCategory + MaintenanceInterval (the rules: how often a
                         job is due) and MaintenanceRecord (the history: when it was
                         last done) — together they drive "what's due / overdue"
  • Chat                 ChatSession, the persisted state of one assistant dialogue

All ORM relationships are spelled out on both sides via `back_populates`, so you can
walk the graph in either direction (e.g. `vehicle.repair_order` or `ro.vehicle`).
"""
from datetime import date
from sqlalchemy import Date, ForeignKey, JSON, String
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship

class Base(DeclarativeBase):
  """All models inherit from this; it carries the shared metadata/registry."""

# ── Repair-order spine ────────────────────────────────────────────────────────

class Vehicle(Base):
  """A car in the shop's system — the root the rest of the graph hangs off.

  Owns its repair orders and its maintenance history. The VIN is the natural key
  (unique, 17 chars); `id` is the surrogate primary key used for foreign keys.
  """
  __tablename__ = "vehicle"
  id: Mapped[int] = mapped_column(primary_key=True)
  vin: Mapped[str] = mapped_column(String(17), unique=True)
  year: Mapped[int]
  make: Mapped[str]
  model: Mapped[str]
  mileage: Mapped[int]
  repair_order: Mapped[list["RepairOrder"]] = relationship(back_populates="vehicle")
  maintenance: Mapped[list["MaintenanceRecord"]] = relationship(back_populates="vehicle")

class RepairOrder(Base):
  """One work order for a vehicle — the unit the extension panel is opened against.

  Carries the customer's stated concern and the odometer at intake, and has exactly
  one inspection (`uselist=False` → a 1-to-1, not a list).
  """
  __tablename__ = "repair_order"
  id: Mapped[int] = mapped_column(primary_key=True)
  ro_number: Mapped[str]
  vehicle_id: Mapped[int] = mapped_column(ForeignKey("vehicle.id"))
  customer_concern: Mapped[str]
  odometer: Mapped[int]
  vehicle: Mapped["Vehicle"] = relationship(back_populates="repair_order")
  inspection: Mapped["Inspection"] = relationship(back_populates="repair_order", uselist=False)

class Inspection(Base):
  """The multi-point inspection for a repair order — a container for its items."""
  __tablename__ = "inspection"
  id: Mapped[int] = mapped_column(primary_key=True)
  repair_order_id: Mapped[int] = mapped_column(ForeignKey("repair_order.id"))
  repair_order: Mapped["RepairOrder"] = relationship(back_populates="inspection")
  items: Mapped[list["InspectionItem"]] = relationship(back_populates="inspection")

class InspectionItem(Base):
  """One finding on an inspection (e.g. "Brakes — Front pads: 2mm remaining").

  `group`/`name` label the finding, `severity` is the traffic-light status the UI
  colors on ("green" | "yellow" | "red"), and `note` is the free-text detail.
  """
  __tablename__ = "inspection_item"
  id: Mapped[int] = mapped_column(primary_key=True)
  inspection_id: Mapped[int] = mapped_column(ForeignKey("inspection.id"))
  group: Mapped[str]
  name: Mapped[str]
  severity: Mapped[str]
  note: Mapped[str] = mapped_column(default="")
  inspection: Mapped["Inspection"] = relationship(back_populates="items")

# ── Diagnosis ─────────────────────────────────────────────────────────────────

class Diagnosis(Base):
  """A saved run of the sound model against an uploaded clip, tied to a repair order.

  Mirrors the model's output: an overall `fault_probability` + `verdict`, a specific
  `engine_knock_probability`, and `top_causes` — a ranked list of {part, p, note}
  dicts stored as JSON (a flexible blob, not a relational child table).
  """
  __tablename__ = "diagnosis"
  id: Mapped[int] = mapped_column(primary_key=True)
  repair_order_id: Mapped[int] = mapped_column(ForeignKey("repair_order.id"))
  filename: Mapped[str]
  fault_probability: Mapped[float]
  verdict: Mapped[str]
  engine_knock_probability: Mapped[float]
  top_causes: Mapped[list[dict]] = mapped_column(JSON)

# ── Maintenance (the "what's due" engine) ─────────────────────────────────────

class JobCategory(Base):
  """A type of service (e.g. "Oil change", "Brake fluid").

  The hub of the maintenance cluster: it has the interval rules that say how often
  it's due, and the records that say when it was actually performed.
  """
  __tablename__ = "job_category"
  id: Mapped[int] = mapped_column(primary_key=True)
  name: Mapped[str]
  intervals: Mapped[list["MaintenanceInterval"]] = relationship(back_populates="job_category")
  records: Mapped[list["MaintenanceRecord"]] = relationship(back_populates="job_category")

class MaintenanceInterval(Base):
  """A rule for how often a job is due — by mileage, and optionally by time.

  `months_interval` is nullable: some jobs are mileage-only. Comparing these rules
  against a vehicle's records + current mileage is what yields "ok / due / overdue".
  """
  __tablename__ = "maintenance_interval"
  id: Mapped[int] = mapped_column(primary_key=True)
  job_category_id: Mapped[int] = mapped_column(ForeignKey('job_category.id'))
  mileage_interval: Mapped[int]
  months_interval: Mapped[int | None] = mapped_column(default=None)
  job_category: Mapped["JobCategory"] = relationship(back_populates="intervals")

class MaintenanceRecord(Base):
  """A history row: a job that was performed on a vehicle at a given mileage/date."""
  __tablename__ = "maintenance_record"
  id: Mapped[int] = mapped_column(primary_key=True)
  vehicle_id: Mapped[int] = mapped_column(ForeignKey("vehicle.id"))
  job_category_id: Mapped[int] = mapped_column(ForeignKey("job_category.id"))
  mileage: Mapped[int]
  performed_at: Mapped[date] = mapped_column(Date)
  description: Mapped[str] = mapped_column(default="")
  vehicle: Mapped["Vehicle"] = relationship(back_populates="maintenance")
  job_category: Mapped["JobCategory"] = relationship(back_populates="records")

# ── Chat ──────────────────────────────────────────────────────────────────────

class ChatSession(Base):
  """The persisted state of one assistant conversation about a repair order.

  `state` is a JSON blob (defaults to `{}`) the agent workflow reads and writes
  each turn, so a session can survive across requests without a fixed column schema.
  """
  __tablename__ = "chat_session"
  id: Mapped[int] = mapped_column(primary_key=True)
  repair_order_id: Mapped[int] = mapped_column(ForeignKey("repair_order.id"))
  state: Mapped[dict] = mapped_column(JSON, default=dict)
