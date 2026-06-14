// View-model types for the side panel. The wire shapes the backend returns are
// mapped into these in api.ts / the chat hook before they reach the components.
import type { ClipMeta } from '../shared/clips';

export type Cause = { part: string; p: number; note: string };
export type Car = { id: number; ro_number: string; vehicle: { year: number; make: string; model: string } };
export type Choice = { id: string; label: string };

export type EstPart = {
  part: string; position: string; quantity: number;
  price_low: number; price_high: number;
  image: string | null; napa_title: string | null; pid: string | null;
};
export type Estimate = {
  operation: string; labor_low: number; labor_high: number;
  total_low: number; total_high: number; parts: EstPart[];
};

// One entry in the chat transcript — a discriminated union on `role`/`kind`.
export type ChatMsg =
  | { role: 'assistant'; kind: 'sound'; clip: ClipMeta | null }
  | { role: 'assistant'; kind: 'diagnosis'; verdict: string; faultP: number; causes: Cause[] }
  | { role: 'assistant'; kind: 'question'; text: string; choices: Choice[]; picked: string | null }
  | { role: 'assistant'; kind: 'recommendation'; summary: string; estimate: Estimate | null }
  | { role: 'user'; text: string };
