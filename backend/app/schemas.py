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
