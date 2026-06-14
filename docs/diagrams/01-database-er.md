# 01 · Database schema (ER)

The Postgres tables (SQLAlchemy 2.0 models in `backend/app/models.py`), Alembic-migrated.
The **spine** is `vehicle → repair_order → inspection → inspection_item`; the rest hangs off it.

```mermaid
erDiagram
  VEHICLE ||--o{ REPAIR_ORDER : "has"
  VEHICLE ||--o{ MAINTENANCE_RECORD : "service history"
  REPAIR_ORDER ||--|| INSPECTION : "has one"
  REPAIR_ORDER ||--o{ DIAGNOSIS : "sound uploads"
  REPAIR_ORDER ||--o{ CHAT_SESSION : "chats"
  INSPECTION ||--o{ INSPECTION_ITEM : "items"
  JOB_CATEGORY ||--o{ MAINTENANCE_INTERVAL : "due every"
  JOB_CATEGORY ||--o{ MAINTENANCE_RECORD : "of kind"

  VEHICLE {
    int id PK
    string vin UK
    int year
    string make
    string model
    int mileage
  }
  REPAIR_ORDER {
    int id PK
    string ro_number
    int vehicle_id FK
    string customer_concern
    int odometer
  }
  INSPECTION {
    int id PK
    int repair_order_id FK
  }
  INSPECTION_ITEM {
    int id PK
    int inspection_id FK
    string group
    string name
    string severity "green | yellow | red"
    string note
  }
  DIAGNOSIS {
    int id PK
    int repair_order_id FK
    string filename
    float fault_probability
    string verdict
    float engine_knock_probability
    json top_causes "[{part, p, note}]"
  }
  JOB_CATEGORY {
    int id PK
    string name
  }
  MAINTENANCE_INTERVAL {
    int id PK
    int job_category_id FK
    int mileage_interval
    int months_interval
  }
  MAINTENANCE_RECORD {
    int id PK
    int vehicle_id FK
    int job_category_id FK
    int mileage
    date performed_at
    string description
  }
  CHAT_SESSION {
    int id PK
    int repair_order_id FK
    json state "{ answers: [...] }"
  }
```

### Reading it
- **`vehicle` 1—N `repair_order`** — a car can have many work orders.
- **`repair_order` 1—1 `inspection`** — each RO carries one inspection (`uselist=False`).
- **`inspection` 1—N `inspection_item`** — the green/yellow/**red** findings the agent keys off.
- **`diagnosis`** — one row per sound upload (audio → fault), `top_causes` is JSONB.
- **`chat_session.state`** — the workflow's server-side memory (the answers so far); this is
  what makes the chat resumable. See [07-state-workflow](07-state-workflow.md).
- **`job_category` / `maintenance_interval` / `maintenance_record`** — the maintenance side:
  intervals (shop policy) vs. a car's history → computes what's *due/overdue*.

### Not in Postgres (on purpose)
The **NAPA/RepairPal estimates** and **part photos** are static reference data — JSON +
images under `backend/app/data/napa/`, read by `estimates.py`. They're versioned with the
code, not stored as mutable rows. See [02-typed-contracts](02-typed-contracts.md).
