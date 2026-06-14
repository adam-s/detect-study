// Port of backend/app/main.py — Hono routes + SSE transport. Response shapes are kept
// snake_case to match the Python backend, so the same extension panel works against :8001.
import './env.js';
import { serve } from '@hono/node-server';
import { and, eq } from 'drizzle-orm';
import { Hono } from 'hono';
import { cors } from 'hono/cors';
import { streamSSE } from 'hono/streaming';
import { mkdirSync, readFileSync, writeFileSync } from 'node:fs';
import { basename, join } from 'node:path';
import { fileURLToPath } from 'node:url';
import { db, HttpError } from './db.js';
import { diagnose } from './diagnose.js';
import { loadRecommendations, loadState } from './maintenance.js';
import { isQuestion } from './schemas.js';
import { chatSession, diagnosis, inspection, inspectionItem, repairOrder, vehicle } from './schema.js';
import { nextTurn } from './workflow.js';

const UPLOAD_DIR = fileURLToPath(new URL('../uploads/', import.meta.url));
const PARTS_DIR = fileURLToPath(new URL('../../backend/app/data/napa/parts_images/', import.meta.url));
mkdirSync(UPLOAD_DIR, { recursive: true });

const vehicleOut = (v: typeof vehicle.$inferSelect) => ({
  id: v.id, vin: v.vin, year: v.year, make: v.make, model: v.model, mileage: v.mileage,
});

const app = new Hono();
app.use('*', cors());

app.onError((err, c) => {
  if (err instanceof HttpError) return c.json({ detail: err.detail }, err.status as 404);
  console.error(err);
  return c.json({ detail: 'internal error' }, 500);
});

app.get('/health', (c) => c.json({ ok: true }));

app.get('/repair-orders', async (c) => {
  const rows = await db.select().from(repairOrder).innerJoin(vehicle, eq(repairOrder.vehicleId, vehicle.id)).orderBy(repairOrder.id);
  return c.json(rows.map((r) => ({ id: r.repair_order.id, ro_number: r.repair_order.roNumber, vehicle: vehicleOut(r.vehicle) })));
});

app.get('/repair-orders/:id', async (c) => {
  const id = Number(c.req.param('id'));
  const ro = (await db.select().from(repairOrder).where(eq(repairOrder.id, id)))[0];
  if (!ro) throw new HttpError(404, 'repair order not found');
  const veh = (await db.select().from(vehicle).where(eq(vehicle.id, ro.vehicleId)))[0];
  const insp = (await db.select().from(inspection).where(eq(inspection.repairOrderId, id)))[0];
  const items = insp ? await db.select().from(inspectionItem).where(eq(inspectionItem.inspectionId, insp.id)) : [];
  return c.json({
    id: ro.id,
    ro_number: ro.roNumber,
    customer_concern: ro.customerConcern,
    odometer: ro.odometer,
    vehicle: vehicleOut(veh),
    inspection: { items: items.map((it) => ({ group: it.group, name: it.name, severity: it.severity, note: it.note })) },
  });
});

app.post('/sound/upload', async (c) => {
  const body = await c.req.parseBody();
  const file = body['file'] as File;
  const repairOrderId = Number(body['repair_order_id']);
  const name = basename(file?.name || 'clip.wav');
  const dest = join(UPLOAD_DIR, name);
  writeFileSync(dest, Buffer.from(await file.arrayBuffer()));
  const result = await diagnose(dest);
  await db.insert(diagnosis).values({
    repairOrderId,
    filename: basename(dest),
    faultProbability: result.fault_probability,
    verdict: result.verdict,
    engineKnockProbability: result.engine_knock_probability,
    topCauses: result.top_causes,
  });
  return c.json(result);
});

app.post('/chat/sessions', async (c) => {
  const { repair_order_id } = await c.req.json();
  const [cs] = await db.insert(chatSession).values({ repairOrderId: repair_order_id, state: {} }).returning({ id: chatSession.id });
  return c.json({ session_id: cs.id });
});

app.post('/chat/:id/turn', async (c) => {
  const id = Number(c.req.param('id'));
  const body = await c.req.json().catch(() => ({}));
  const answer = body?.answer ?? null;
  const turn = await nextTurn(id, answer); // 404s here, before streaming starts
  return streamSSE(c, async (stream) => {
    const text = isQuestion(turn) ? turn.text : turn.summary;
    for (const word of text.split(' ')) {
      await stream.writeSSE({ data: JSON.stringify({ type: 'token', text: word + ' ' }) });
      await stream.sleep(30);
    }
    if (isQuestion(turn)) {
      await stream.writeSSE({ data: JSON.stringify({ type: 'choices', choices: turn.choices }) });
    } else {
      await stream.writeSSE({ data: JSON.stringify({ type: 'recommendation', ...turn }) });
    }
    await stream.writeSSE({ data: JSON.stringify({ type: 'done' }) });
  });
});

app.post('/chat/:id/cancel', async (c) => {
  const id = Number(c.req.param('id'));
  await db.update(chatSession).set({ state: {} }).where(eq(chatSession.id, id));
  return c.json({ ok: true });
});

app.get('/vehicles/:id/maintenance-state', async (c) => c.json(await loadState(Number(c.req.param('id')))));
app.get('/vehicles/:id/recommendations', async (c) => c.json(await loadRecommendations(Number(c.req.param('id')))));

app.get('/parts/:file', (c) => {
  try {
    const buf = readFileSync(join(PARTS_DIR, basename(c.req.param('file'))));
    return c.body(buf, 200, { 'Content-Type': 'image/jpeg' });
  } catch {
    return c.json({ detail: 'not found' }, 404);
  }
});

const port = Number(process.env.PORT ?? 8001);
serve({ fetch: app.fetch, port });
console.log(`detect-study TypeScript backend on http://localhost:${port}`);
