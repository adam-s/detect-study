// Wire shapes (Zod) — kept snake_case to match the Python backend exactly, so the SAME
// extension panel works against :8001. Pydantic v2 → Zod.
import { z } from 'zod';

// ── the agent's typed output (the contract the UI renders) ──
export const ChoiceSchema = z.object({ id: z.string(), label: z.string() });
export const QuestionSchema = z.object({
  text: z.string(),
  choices: z.array(ChoiceSchema),
});
export type Question = z.infer<typeof QuestionSchema>;

// ── the priced estimate (computed from RepairPal/NAPA data, not the LLM) ──
export const EstimatePartSchema = z.object({
  part: z.string(),
  position: z.string(),
  quantity: z.number(),
  price_low: z.number(),
  price_high: z.number(),
  image: z.string().nullable(),
  napa_title: z.string().nullable(),
  pid: z.string().nullable(),
});
export type EstimatePart = z.infer<typeof EstimatePartSchema>;

export const EstimateSchema = z.object({
  operation: z.string(),
  labor_low: z.number(),
  labor_high: z.number(),
  total_low: z.number(),
  total_high: z.number(),
  parts: z.array(EstimatePartSchema),
});
export type Estimate = z.infer<typeof EstimateSchema>;

export const RecommendationCardSchema = z.object({
  summary: z.string(),
  estimate: EstimateSchema.nullable(),
});
export type RecommendationCard = z.infer<typeof RecommendationCardSchema>;

// a turn is one or the other
export type Turn = Question | RecommendationCard;
export const isQuestion = (t: Turn): t is Question => 'choices' in t;

// ── request bodies ──
export const SessionRequestSchema = z.object({ repair_order_id: z.number() });
export const TurnRequestSchema = z.object({ answer: z.string().nullable().optional() });

// ── grounding injected into the agent (mirror diagnose.py output) ──
export interface Deps {
  concern: string;
  verdict: string;
  faultProbability: number;
  topCause: string;
  redItems: string[];
}
