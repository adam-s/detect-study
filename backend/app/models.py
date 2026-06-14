from datetime import date
from sqlalchemy import Date, ForeignKey, JSON, String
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
  maintenance: Mapped[list["MaintenanceRecord"]] = relationship(back_populates="vehicle")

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

class JobCategory(Base):
  __tablename__ = "job_category"
  id: Mapped[int] = mapped_column(primary_key=True)
  name: Mapped[str]
  intervals: Mapped[list["MaintenanceInterval"]] = relationship(back_populates="job_category")
  records: Mapped[list["MaintenanceRecord"]] = relationship(back_populates="job_category")

class MaintenanceInterval(Base):
  __tablename__ = "maintenance_interval"
  id: Mapped[int] = mapped_column(primary_key=True)
  job_category_id: Mapped[int] = mapped_column(ForeignKey('job_category.id'))
  mileage_interval: Mapped[int]
  months_interval: Mapped[int | None] = mapped_column(default=None)
  job_category: Mapped["JobCategory"] = relationship(back_populates="intervals")

class MaintenanceRecord(Base):
  __tablename__ = "maintenance_record"
  id: Mapped[int] = mapped_column(primary_key=True)
  vehicle_id: Mapped[int] = mapped_column(ForeignKey("vehicle.id"))
  job_category_id: Mapped[int] = mapped_column(ForeignKey("job_category.id"))
  mileage: Mapped[int]
  performed_at: Mapped[date] = mapped_column(Date)
  description: Mapped[str] = mapped_column(default="")
  vehicle: Mapped["Vehicle"] = relationship(back_populates="maintenance")
  job_category: Mapped["JobCategory"] = relationship(back_populates="records")

class ChatSession(Base):
  __tablename__ = "chat_session"
  id: Mapped[int] = mapped_column(primary_key=True)
  repair_order_id: Mapped[int] = mapped_column(ForeignKey("repair_order.id"))
  state: Mapped[dict] = mapped_column(JSON, default=dict)