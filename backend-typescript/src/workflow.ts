// Port of backend/app/workflow.py — the bounded chat turn, modeled as a real Mastra Workflow.
//
// The Python side is a pydantic-graph. The Mastra parallel is createWorkflow/createStep: a
// `prepare` step (load session, fold in the new answer, persist) feeds a `.branch()` that runs
// EITHER the ask-question step (turns 1..N) OR the build-recommendation step (the final turn).
// The route drives it via nextTurn() and streams whichever turn the branch produced.
import { eq } from 'drizzle-orm';
import { z } from 'zod';
import { createStep, createWorkflow } from '@mastra/core/workflows';
import { askQuestion } from './agent.js';
import { db, getOr404, HttpError } from './db.js';
import { estimateFor } from './estimates.js';
import { buildDeps } from './grounding.js';
import { chatSession, repairOrder } from './schema.js';
import {
  QuestionSchema,
  RecommendationCardSchema,
  type RecommendationCard,
  type Turn,
} from './schemas.js';

const QUESTION_TURNS = 2;

// step ids — also the keys under which `.branch()` returns each branch's output
const ASK = 'ask-question';
const RECOMMEND = 'build-recommendation';

/** The final turn — a REAL RepairPal estimate (itemized NAPA parts + price range), computed. */
export async function buildRecommendation(repairOrderId: number): Promise<RecommendationCard> {
  const ro = await getOr404(
    (await db.select().from(repairOrder).where(eq(repairOrder.id, repairOrderId)))[0],
    'repair order',
  );
  const est = estimateFor(ro.roNumber);
  if (!est) return { summary: 'No itemized estimate is on file for this repair.', estimate: null };
  return { summary: `Based on the complaint and inspection, here’s the estimate for ${est.operation}:`, estimate: est };
}

// ── workflow steps ──────────────────────────────────────────────────────────
const PreparedSchema = z.object({ repairOrderId: z.number(), answers: z.array(z.string()) });

// load the session, fold the new answer into its state, persist — the workflow's only writer
const prepareStep = createStep({
  id: 'prepare-session',
  inputSchema: z.object({ sessionId: z.number(), answer: z.string().nullable() }),
  outputSchema: PreparedSchema,
  execute: async ({ inputData }) => {
    const cs = await getOr404(
      (await db.select().from(chatSession).where(eq(chatSession.id, inputData.sessionId)))[0],
      'chat session',
    );
    const answers = [...(cs.state?.answers ?? [])];
    if (inputData.answer != null) answers.push(inputData.answer);
    await db.update(chatSession).set({ state: { answers } }).where(eq(chatSession.id, inputData.sessionId));
    return { repairOrderId: cs.repairOrderId, answers };
  },
});

// turns 1..N: ask the next grounded question
const askStep = createStep({
  id: ASK,
  inputSchema: PreparedSchema,
  outputSchema: QuestionSchema,
  execute: async ({ inputData }) => askQuestion(await buildDeps(inputData.repairOrderId), inputData.answers.length),
});

// final turn: compute the itemized estimate
const recommendStep = createStep({
  id: RECOMMEND,
  inputSchema: PreparedSchema,
  outputSchema: RecommendationCardSchema,
  execute: async ({ inputData }) => buildRecommendation(inputData.repairOrderId),
});

// prepare → branch(ask | recommend). The branch keys its result by the chosen step's id.
const turnWorkflow = createWorkflow({
  id: 'chat-turn',
  inputSchema: z.object({ sessionId: z.number(), answer: z.string().nullable() }),
  outputSchema: z.object({
    [ASK]: QuestionSchema.optional(),
    [RECOMMEND]: RecommendationCardSchema.optional(),
  }),
})
  .then(prepareStep)
  .branch([
    [async ({ inputData }) => inputData.answers.length < QUESTION_TURNS, askStep],
    [async ({ inputData }) => inputData.answers.length >= QUESTION_TURNS, recommendStep],
  ])
  .commit();

/** Given a session + a new answer, run the turn workflow and return the produced turn. */
export async function nextTurn(sessionId: number, answer: string | null): Promise<Turn> {
  // preserve the 404 contract BEFORE the route starts streaming (a workflow throw would be a 500)
  await getOr404((await db.select().from(chatSession).where(eq(chatSession.id, sessionId)))[0], 'chat session');

  const run = await turnWorkflow.createRun();
  const res = await run.start({ inputData: { sessionId, answer } });
  if (res.status !== 'success') throw new HttpError(500, `turn workflow ${res.status}`);

  const out = res.result as { [ASK]?: Turn; [RECOMMEND]?: Turn };
  const turn = out[ASK] ?? out[RECOMMEND];
  if (!turn) throw new HttpError(500, 'turn workflow produced no result');
  return turn;
}
