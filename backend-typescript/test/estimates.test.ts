// Port of backend/tests/test_estimates.py — NAPA/RepairPal lookup. Reads the shared JSON, no DB/LLM.
import { describe, expect, it } from 'vitest';
import { estimateFor } from '../src/estimates.js';

const ALL_ROS = ['RO-1001', 'RO-1002', 'RO-1003', 'RO-1004', 'RO-1005'];

describe('estimateFor', () => {
  it('civic is itemized with NAPA identity', () => {
    const e = estimateFor('RO-1001');
    expect(e).not.toBeNull();
    expect(e!.operation).toBe('Brake Pad and Rotor Replacement');
    expect(e!.parts.length).toBeGreaterThanOrEqual(4);
    expect(e!.total_low).toBeLessThanOrEqual(e!.total_high);
    // parts carry NAPA identity + a photo file
    const pads = e!.parts.find((p) => p.part === 'Disc Brake Pad Set');
    expect(pads).toBeDefined();
    expect(pads!.image?.endsWith('.jpg')).toBe(true);
    expect(pads!.napa_title).toBeTruthy();
  });

  it('falls back past labor-only jobs', () => {
    // RO-1002's first jobs (Serpentine Belt, Oil Change) are labor-only → must skip to a parted job
    const e = estimateFor('RO-1002');
    expect(e).not.toBeNull();
    expect(e!.parts.length).toBeGreaterThanOrEqual(1);
  });

  it('every RO resolves cleanly', () => {
    // each RO either has a coherent itemized estimate or cleanly null — never broken
    for (const ro of ALL_ROS) {
      const e = estimateFor(ro);
      expect(e === null || (e.parts.length > 0 && e.total_low <= e.total_high && e.labor_low <= e.labor_high)).toBe(true);
    }
  });

  it('unknown RO is null', () => {
    expect(estimateFor('RO-9999')).toBeNull();
  });
});
