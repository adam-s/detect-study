from sqlalchemy import JSON, ForeignKey, String
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship

class Base(DeclarativeBase):
  """All models inherit from this; it carries the shared metadata/registry."""

class Vehicle(Base):
  __tablename__ = "vehicle"
  id: Mapped[int] = mapped_column(primary_key=True)
  vin: Mapped[str] = mapped_column(String(17), unique=True)
  year: Mapped[int]
  make: Mapped[str]
  model: Mapped[str]
  mileage: Mapped[int]
  repair_order: Mapped[list["RepairOrder"]] = relationship(back_populates="vehicle")

class RepairOrder(Base):
  __tablename__ = "repair_order"
  id: Mapped[int] = mapped_column(primary_key=True)
  ro_number: Mapped[str]
  vehicle_id: Mapped[int] = mapped_column(ForeignKey("vehicle.id"))
  customer_concern: Mapped[str]
  odometer: Mapped[int]
  vehicle: Mapped["Vehicle"] = relationship(back_populates="repair_order")
  inspection: Mapped["Inspection"] = relationship(back_populates="repair_order", uselist=False)

class Inspection(Base):
  __tablename__ = "inspection"
  id: Mapped[int] = mapped_column(primary_key=True)
  repair_order_id: Mapped[int] = mapped_column(ForeignKey("repair_order.id"))
  repair_order: Mapped["RepairOrder"] = relationship(back_populates="inspection")
  items: Mapped[list["InspectionItem"]] = relationship(back_populates="inspection")

class InspectionItem(Base):
  __tablename__ = "inspection_item"
  id: Mapped[int] = mapped_column(primary_key=True)
  inspection_id: Mapped[int] = mapped_column(ForeignKey("inspection.id"))
  group: Mapped[str]
  name: Mapped[str]
  severity: Mapped[str]
  note: Mapped[str] = mapped_column(default="")
  inspection: Mapped["Inspection"] = relationship(back_populates="items")

class Diagnosis(Base):
  __tablename__ = "diagnosis"
  id: Mapped[int] = mapped_column(primary_key=True)
  repair_order_id: Mapped[int] = mapped_column(ForeignKey("repair_order.id"))
  filename: Mapped[str]
  fault_probability: Mapped[float]
  verdict: Mapped[str]
  engine_knock_probability: Mapped[float]
  top_causes: Mapped[list[dict]] = mapped_column(JSON)