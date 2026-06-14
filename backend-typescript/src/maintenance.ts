// Port of backend/app/maintenance.py — pure due/overdue logic + Drizzle loaders.
import { and, eq } from 'drizzle-orm';
import { db, getOr404 } from './db.js';
import { inspection, inspectionItem, jobCategory, maintenanceInterval, maintenanceRecord, repairOrder, vehicle } from './schema.js';

const DUE_SOON_WINDOW = 1_000;

export type DueItem = {
  job_category: string;
  status: 'overdue' | 'due_soon' | 'ok' | 'never_done';
  last_mileage: number | null;
  due_at_mileage: number | null;
  miles_over: number;
};
export type Recommendation = { job: string; reason: string; severity: 'green' | 'yellow' | 'red' };

type Interval = { jobCategoryName: string; mileageInterval: number };
type Record_ = { jobCategoryName: string; mileage: number };

/** Pure: (intervals, this car's records, its mileage) -> a due/overdue list. No DB. */
export function computeDue(intervals: Interval[], records: Record_[], currentMileage: number): DueItem[] {
  const byCat = new Map<string, Record_[]>();
  for (const r of records) {
    const arr = byCat.get(r.jobCategoryName) ?? [];
    arr.push(r);
    byCat.set(r.jobCategoryName, arr);
  }
  const out: DueItem[] = [];
  for (const iv of intervals) {
    const recs = byCat.get(iv.jobCategoryName) ?? [];
    if (recs.length === 0) {
      out.push({ job_category: iv.jobCategoryName, status: 'never_done', last_mileage: null, due_at_mileage: null, miles_over: 0 });
      continue;
    }
    const last = recs.reduce((a, b) => (b.mileage > a.mileage ? b : a)); // latest service = highest odometer
    const dueAt = last.mileage + iv.mileageInterval;
    const milesOver = currentMileage - dueAt;
    const status = milesOver >= 0 ? 'overdue' : milesOver >= -DUE_SOON_WINDOW ? 'due_soon' : 'ok';
    out.push({ job_category: iv.jobCategoryName, status, last_mileage: last.mileage, due_at_mileage: dueAt, miles_over: Math.max(milesOver, 0) });
  }
  return out;
}

/** Fuse the maintenance gap with the red inspection findings into one ranked list. */
export function recommend(due: DueItem[], redItems: string[]): Recommendation[] {
  const recs: Recommendation[] = [];
  for (const d of due) {
    if (d.status === 'overdue') recs.push({ job: d.job_category, reason: `${d.miles_over} mi past interval`, severity: 'red' });
    else if (d.status === 'due_soon' || d.status === 'never_done') recs.push({ job: d.job_category, reason: `maintenance ${d.status}`, severity: 'yellow' });
  }
  for (const name of redItems) recs.push({ job: name, reason: 'inspection flagged red', severity: 'red' });
  recs.sort((a, b) => (a.severity === 'red' ? 0 : 1) - (b.severity === 'red' ? 0 : 1)); // red first
  return recs;
}

// ── IO loaders (DB → the pure functions) ──
export async function loadState(vehicleId: number): Promise<DueItem[]> {
  const veh = await getOr404((await db.select().from(vehicle).where(eq(vehicle.id, vehicleId)))[0], 'vehicle');
  const records = await db
    .select({ jobCategoryName: jobCategory.name, mileage: maintenanceRecord.mileage })
    .from(maintenanceRecord)
    .innerJoin(jobCategory, eq(maintenanceRecord.jobCategoryId, jobCategory.id))
    .where(eq(maintenanceRecord.vehicleId, vehicleId));
  const intervals = await db
    .select({ jobCategoryName: jobCategory.name, mileageInterval: maintenanceInterval.mileageInterval })
    .from(maintenanceInterval)
    .innerJoin(jobCategory, eq(maintenanceInterval.jobCategoryId, jobCategory.id));
  return computeDue(intervals, records, veh.mileage);
}

export async function loadRecommendations(vehicleId: number): Promise<Recommendation[]> {
  const due = await loadState(vehicleId);
  const red = await db
    .select({ name: inspectionItem.name })
    .from(inspectionItem)
    .innerJoin(inspection, eq(inspectionItem.inspectionId, inspection.id))
    .innerJoin(repairOrder, eq(inspection.repairOrderId, repairOrder.id))
    .where(and(eq(repairOrder.vehicleId, vehicleId), eq(inspectionItem.severity, 'red')));
  return recommend(due, red.map((r) => r.name));
}
