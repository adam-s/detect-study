from typing import Literal

from pydantic import BaseModel, ConfigDict

class _Orm(BaseModel):
  # from_attributes lets Pydantic read ORM objects (ro.vehicle.year), not just dicts.
  model_config = ConfigDict(from_attributes=True)

class ItemOut(_Orm):
  group: str
  name: str
  severity: Literal["green", "yellow", "red"]
  note: str

class VehicleOut(_Orm):
  id: int
  vin: str
  year: int
  make: str
  model: str
  mileage: int

class InspectionOut(_Orm):
  items: list[ItemOut]

class RepairOrderOut(_Orm):
  id: int
  ro_number: str
  customer_concern: str
  odometer: int
  vehicle: VehicleOut
  inspection: InspectionOut

class CauseOut(BaseModel):
  part: str
  p: float
  note: str

class DiagnosisOut(BaseModel):
  file: str
  fault_probability: float
  verdict: str
  engine_knock_probability: float
  top_causes: list[CauseOut]

class TurnRequest(BaseModel):
  repair_order_id: int

class DueItemOut(_Orm):
  job_category: str
  status: str
  last_mileage: int | None
  due_at_mileage: int | None
  miles_over: int

class RecommendationOut(_Orm):
  job: str
  reason: str
  severity: Literal["green", "yellow", "red"]

class RepairOrderSummary(_Orm):
  id: int
  ro_number: str
  vehicle: VehicleOut

class SessionRequest(BaseModel):
  repair_order_id: int

class TurnRequest(BaseModel):
  answer: str | None = None   