// Port of backend/app/agent.py — a Mastra agent that returns a typed Question (Zod-validated
// structured output) from Qwen, with a canned keyless fallback so the demo always runs.
import './env.js';
import { createOpenAI } from '@ai-sdk/openai';
import { Agent } from '@mastra/core/agent';
import { QuestionSchema, type Deps, type Question } from './schemas.js';

const QWEN_URL = process.env.QWEN_BASE_URL;

// keyless stand-in: two distinct canned questions so the demo varies without an LLM
const CANNED: Question[] = [
  {
    text: 'When does the noise happen?',
    choices: [
      { id: 'braking', label: 'Only while braking' },
      { id: 'coldstart', label: 'On cold start, then fades' },
      { id: 'rpm', label: 'Constantly, rising with engine RPM' },
    ],
  },
  {
    text: 'Does the feel change while it happens?',
    choices: [
      { id: 'pedal', label: 'A pulse in the brake pedal' },
      { id: 'wheel', label: 'A shimmy in the steering wheel' },
      { id: 'steady', label: 'No — steady and constant' },
    ],
  },
];

function groundingPrompt(deps: Deps, turnIndex: number): string {
  const reds = deps.redItems.join(', ') || 'none';
  return [
    "You are a master auto-mechanic's assistant. Ask the SINGLE best multiple-choice question",
    'that would most narrow down the true cause — do not diagnose yet.',
    `Customer concern: ${JSON.stringify(deps.concern)}.`,
    `Sound model: verdict ${JSON.stringify(deps.verdict)}, fault probability ${Math.round(deps.faultProbability * 100)}%,`,
    `most-likely area: ${deps.topCause} (it cannot name the exact part from audio — narrow that with the question).`,
    `Red inspection findings: ${reds}.`,
    'Give 3–4 concrete choices, each phrased as something the mechanic would observe, with a short id (a, b, c) and a label.',
    `This is question turn ${turnIndex}; ask something distinct from earlier turns.`,
  ].join('\n');
}

// real model = Modal-hosted Qwen2.5-14B (OpenAI-compatible vLLM). Use .chat() — the AI SDK 3.x
// default is the Responses API, which vLLM does not implement (only /chat/completions does).
let agent: Agent | null = null;
if (QWEN_URL) {
  const openai = createOpenAI({ baseURL: QWEN_URL, apiKey: process.env.QWEN_API_KEY ?? 'modal' });
  agent = new Agent({
    id: 'mechanic-assistant',
    name: 'mechanic-assistant',
    instructions: "You are a master auto-mechanic's assistant that asks one grounded multiple-choice question at a time.",
    model: openai.chat('Qwen/Qwen2.5-14B-Instruct'),
  });
}

/** Ask the next grounded question — Qwen if wired, else a canned question (varies by turn). */
export async function askQuestion(deps: Deps, turnIndex: number): Promise<Question> {
  if (agent) {
    try {
      const res = await agent.generate(groundingPrompt(deps, turnIndex), {
        structuredOutput: { schema: QuestionSchema },
      });
      const q = res.object as Question | undefined;
      if (q && q.text && Array.isArray(q.choices) && q.choices.length) return q;
    } catch (err) {
      console.error('Qwen question failed — falling back to canned:', err);
    }
  }
  return CANNED[Math.min(turnIndex, CANNED.length - 1)];
}
