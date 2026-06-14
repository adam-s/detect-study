// Port of backend/app/estimates.py — reads the SAME NAPA/RepairPal JSON the Python backend
// uses (backend/app/data/napa/), so both backends serve identical estimates.
import { readFileSync } from 'node:fs';
import type { Estimate, EstimatePart } from './schemas.js';

const DATA = new URL('../../backend/app/data/napa/', import.meta.url);

type Variant = {
  labor_low?: number;
  labor_high?: number;
  total_low?: number;
  total_high?: number;
  parts?: Array<{ part: string; position?: string; quantity: number; price_low: number; price_high: number }>;
};
type Job = { operation: string; variants?: Variant[] };
type Ro = { ro: string; jobs?: Job[] };
type PartMeta = { image_file?: string; napa_title?: string; pid?: string };

let _ros: Map<string, Ro> | null = null;
let _idx: Record<string, PartMeta> | null = null;

function load(): { ros: Map<string, Ro>; idx: Record<string, PartMeta> } {
  if (!_ros || !_idx) {
    const ros: Ro[] = JSON.parse(readFileSync(new URL('priority_ros.json', DATA), 'utf8'));
    _ros = new Map(ros.map((r) => [r.ro, r]));
    _idx = JSON.parse(readFileSync(new URL('parts_index.json', DATA), 'utf8'));
  }
  // non-null: both are assigned together in the guard above (TS can't narrow module lets)
  return { ros: _ros!, idx: _idx! };
}

/** The RepairPal estimate for an RO's first job WITH priced parts, itemized with NAPA identity. */
export function estimateFor(roNumber: string, operation?: string): Estimate | null {
  const { ros, idx } = load();
  const ro = ros.get(roNumber);
  if (!ro || !ro.jobs?.length) return null;
  const candidates = operation ? ro.jobs.filter((j) => j.operation === operation) : ro.jobs;

  // many jobs (belt, oil, diagnosis) are listed but labor-only — skip to one with priced parts
  let job: Job | undefined;
  let v: Variant | undefined;
  for (const j of candidates) {
    const parted = (j.variants ?? []).filter((x) => x.parts && x.parts.length > 0);
    if (parted.length) {
      job = j;
      v = parted.reduce((a, b) => ((b.parts?.length ?? 0) > (a.parts?.length ?? 0) ? b : a)); // most complete
      break;
    }
  }
  if (!job || !v) return null;

  const parts: EstimatePart[] = (v.parts ?? []).map((p) => {
    const meta = idx[p.part] ?? {};
    return {
      part: p.part,
      position: p.position ?? '',
      quantity: p.quantity,
      price_low: p.price_low,
      price_high: p.price_high,
      image: meta.image_file ?? null,
      napa_title: meta.napa_title ?? null,
      pid: meta.pid ?? null,
    };
  });

  const laborLow = v.labor_low ?? 0;
  const laborHigh = v.labor_high ?? 0;
  // use RepairPal's own quoted total (not the sum of NAPA-matched part prices, which differ)
  const sum = (k: 'price_low' | 'price_high') => parts.reduce((s, p) => s + p[k] * p.quantity, 0);
  const totalLow = v.total_low ?? Math.round((laborLow + sum('price_low')) * 100) / 100;
  const totalHigh = v.total_high ?? Math.round((laborHigh + sum('price_high')) * 100) / 100;

  return { operation: job.operation, labor_low: laborLow, labor_high: laborHigh, total_low: totalLow, total_high: totalHigh, parts };
}
