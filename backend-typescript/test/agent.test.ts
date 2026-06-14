// Port of backend/tests/test_agent.py — the structured-output contract, verified WITHOUT a real LLM.
//
// The Python test swaps in pydantic-ai's TestModel. Here the equivalent is the keyless path:
// with QWEN_BASE_URL empty, askQuestion() returns its canned (schema-valid) Question. Node's
// loadEnvFile does not override an already-set var, so emptying it before import is deterministic.
import { describe, expect, it } from 'vitest';
import { QuestionSchema, type Deps } from '../src/schemas.js';

process.env.QWEN_BASE_URL = ''; // force the offline canned path before agent.ts reads it
const { askQuestion } = await import('../src/agent.js');

const DEPS: Deps = {
  concern: 'grinding when braking',
  verdict: 'likely fault',
  faultProbability: 0.82,
  topCause: 'brakes',
  redItems: ['Front brake pads'],
};

describe('askQuestion (keyless contract)', () => {
  it('returns a typed Question with id+label choices', async () => {
    const q = await askQuestion(DEPS, 0);
    expect(() => QuestionSchema.parse(q)).not.toThrow();
    expect(typeof q.text).toBe('string');
    expect(q.choices.length).toBeGreaterThan(0);
    for (const c of q.choices) {
      expect(c.id).toBeTruthy();
      expect(c.label).toBeTruthy();
    }
  });

  it('varies the question across turns', async () => {
    const q0 = await askQuestion(DEPS, 0);
    const q1 = await askQuestion(DEPS, 1);
    expect(q1.text).not.toBe(q0.text); // distinct canned question per turn
  });
});
