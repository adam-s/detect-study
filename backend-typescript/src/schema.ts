// Drizzle schema — mirrors backend/app/models.py exactly (same table + column names),
// so the TypeScript backend reads/writes the SAME Postgres the Python backend created.
import { relations } from 'drizzle-orm';
import { date, doublePrecision, integer, json, pgTable, serial, text, varchar } from 'drizzle-orm/pg-core';

export const vehicle = pgTable('vehicle', {
  id: serial('id').primaryKey(),
  vin: varchar('vin', { length: 17 }).notNull().unique(),
  year: integer('year').notNull(),
  make: text('make').notNull(),
  model: text('model').notNull(),
  mileage: integer('mileage').notNull(),
});

export const repairOrder = pgTable('repair_order', {
  id: serial('id').primaryKey(),
  roNumber: text('ro_number').notNull(),
  vehicleId: integer('vehicle_id').notNull().references(() => vehicle.id),
  customerConcern: text('customer_concern').notNull(),
  odometer: integer('odometer').notNull(),
});

export const inspection = pgTable('inspection', {
  id: serial('id').primaryKey(),
  repairOrderId: integer('repair_order_id').notNull().references(() => repairOrder.id),
});

export const inspectionItem = pgTable('inspection_item', {
  id: serial('id').primaryKey(),
  inspectionId: integer('inspection_id').notNull().references(() => inspection.id),
  group: text('group').notNull(),
  name: text('name').notNull(),
  severity: text('severity').notNull(), // 'green' | 'yellow' | 'red'
  note: text('note').notNull().default(''),
});

export const diagnosis = pgTable('diagnosis', {
  id: serial('id').primaryKey(),
  repairOrderId: integer('repair_order_id').notNull().references(() => repairOrder.id),
  filename: text('filename').notNull(),
  faultProbability: doublePrecision('fault_probability').notNull(),
  verdict: text('verdict').notNull(),
  engineKnockProbability: doublePrecision('engine_knock_probability').notNull(),
  topCauses: json('top_causes').$type<Array<{ part: string; p: number; note: string }>>().notNull(),
});

export const jobCategory = pgTable('job_category', {
  id: serial('id').primaryKey(),
  name: text('name').notNull(),
});

export const maintenanceInterval = pgTable('maintenance_interval', {
  id: serial('id').primaryKey(),
  jobCategoryId: integer('job_category_id').notNull().references(() => jobCategory.id),
  mileageInterval: integer('mileage_interval').notNull(),
  monthsInterval: integer('months_interval'),
});

export const maintenanceRecord = pgTable('maintenance_record', {
  id: serial('id').primaryKey(),
  vehicleId: integer('vehicle_id').notNull().references(() => vehicle.id),
  jobCategoryId: integer('job_category_id').notNull().references(() => jobCategory.id),
  mileage: integer('mileage').notNull(),
  performedAt: date('performed_at').notNull(),
  description: text('description').notNull().default(''),
});

export const chatSession = pgTable('chat_session', {
  id: serial('id').primaryKey(),
  repairOrderId: integer('repair_order_id').notNull().references(() => repairOrder.id),
  state: json('state').$type<{ answers?: string[] }>().notNull().default({}),
});

// relations (for db.query.* convenience loads)
export const repairOrderRel = relations(repairOrder, ({ one, many }) => ({
  vehicle: one(vehicle, { fields: [repairOrder.vehicleId], references: [vehicle.id] }),
  inspection: one(inspection, { fields: [repairOrder.id], references: [inspection.repairOrderId] }),
}));
export const inspectionRel = relations(inspection, ({ one, many }) => ({
  repairOrder: one(repairOrder, { fields: [inspection.repairOrderId], references: [repairOrder.id] }),
  items: many(inspectionItem),
}));
export const inspectionItemRel = relations(inspectionItem, ({ one }) => ({
  inspection: one(inspection, { fields: [inspectionItem.inspectionId], references: [inspection.id] }),
}));
export const vehicleRel = relations(vehicle, ({ many }) => ({
  repairOrders: many(repairOrder),
  maintenance: many(maintenanceRecord),
}));
export const maintenanceRecordRel = relations(maintenanceRecord, ({ one }) => ({
  jobCategory: one(jobCategory, { fields: [maintenanceRecord.jobCategoryId], references: [jobCategory.id] }),
  vehicle: one(vehicle, { fields: [maintenanceRecord.vehicleId], references: [vehicle.id] }),
}));
export const maintenanceIntervalRel = relations(maintenanceInterval, ({ one }) => ({
  jobCategory: one(jobCategory, { fields: [maintenanceInterval.jobCategoryId], references: [jobCategory.id] }),
}));
