// Port of backend/app/grounding.py — load the RO + its latest diagnosis + red findings,
// assemble the agent's grounding (Deps). DB ↔ Deps bridge; one direction only.
import { and, desc, eq } from 'drizzle-orm';
import { db, getOr404 } from './db.js';
import type { Deps } from './schemas.js';
import { diagnosis, inspection, inspectionItem, repairOrder } from './schema.js';

export async function buildDeps(repairOrderId: number): Promise<Deps> {
  const ro = await getOr404((await db.select().from(repairOrder).where(eq(repairOrder.id, repairOrderId)))[0], 'repair order');

  const diag = (
    await db.select().from(diagnosis).where(eq(diagnosis.repairOrderId, repairOrderId)).orderBy(desc(diagnosis.id)).limit(1)
  )[0];

  const red = await db
    .select({ name: inspectionItem.name })
    .from(inspectionItem)
    .innerJoin(inspection, eq(inspectionItem.inspectionId, inspection.id))
    .where(and(eq(inspection.repairOrderId, repairOrderId), eq(inspectionItem.severity, 'red')));

  return {
    concern: ro.customerConcern,
    verdict: diag?.verdict ?? 'no sound analysis yet',
    faultProbability: diag?.faultProbability ?? 0,
    topCause: diag?.topCauses?.[0]?.part ?? 'unknown',
    redItems: red.map((r) => r.name),
  };
}
