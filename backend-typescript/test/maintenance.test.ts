// Port of backend/tests/test_maintenance.py — pure due/overdue logic. No DB, no LLM.
import { describe, expect, it } from 'vitest';
import { computeDue, recommend, type DueItem } from '../src/maintenance.js';

const iv = (name: string, miles: number) => ({ jobCategoryName: name, mileageInterval: miles });
const rec = (name: string, miles: number) => ({ jobCategoryName: name, mileage: miles });

describe('computeDue', () => {
  it('overdue computes miles over', () => {
    // last at 64k, interval 5k → due at 69k, now 71k → overdue by 2000
    const out = computeDue([iv('Oil Change', 5_000)], [rec('Oil Change', 64_000)], 71_000);
    expect(out).toHaveLength(1);
    expect(out[0].status).toBe('overdue');
    expect(out[0].due_at_mileage).toBe(69_000);
    expect(out[0].miles_over).toBe(2_000);
  });

  it('never_done when no record', () => {
    const out = computeDue([iv('Brake Service', 30_000)], [], 50_000);
    expect(out[0].status).toBe('never_done');
    expect(out[0].last_mileage).toBeNull();
    expect(out[0].miles_over).toBe(0);
  });

  it('ok vs due_soon window', () => {
    // interval 5k, last 95k → due at 100k
    expect(computeDue([iv('Oil', 5_000)], [rec('Oil', 95_000)], 98_000)[0].status).toBe('ok'); // -2000 → ok
    expect(computeDue([iv('Oil', 5_000)], [rec('Oil', 95_000)], 99_500)[0].status).toBe('due_soon'); // -500 → soon
  });

  it('latest record wins', () => {
    const out = computeDue([iv('Oil', 5_000)], [rec('Oil', 40_000), rec('Oil', 95_000)], 98_000);
    expect(out[0].last_mileage).toBe(95_000);
  });
});

describe('recommend', () => {
  it('ranks red first', () => {
    const due: DueItem[] = [
      { job_category: 'Brake Service', status: 'overdue', last_mileage: 60_000, due_at_mileage: 90_000, miles_over: 8_000 }, // red
      { job_category: 'Oil Change', status: 'never_done', last_mileage: null, due_at_mileage: null, miles_over: 0 }, // yellow
    ];
    const recs = recommend(due, ['Front brake pads']); // red inspection item
    expect(recs[0].severity).toBe('red'); // red sorted first
    expect(recs.some((r) => r.job === 'Front brake pads' && r.severity === 'red')).toBe(true);
    expect(recs.some((r) => r.job === 'Oil Change' && r.severity === 'yellow')).toBe(true);
  });
});
