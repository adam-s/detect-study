import json
import os
from dataclasses import dataclass

from pydantic import BaseModel
from pydantic_ai import Agent, RunContext
from pydantic_ai.messages import ModelMessage, ModelResponse, ToolCallPart
from pydantic_ai.models.function import AgentInfo, FunctionModel
from pydantic_ai.models.openai import OpenAIChatModel
from pydantic_ai.providers.openai import OpenAIProvider


# ---- the agent's TYPED output (the contract the UI renders) ----
class Choice(BaseModel):
  id: str
  label: str


class Question(BaseModel):
  text: str
  choices: list[Choice]


# ---- the runtime DEPENDENCIES the agent is grounded on (mirror diagnose.py's output) ----
@dataclass
class Deps:
  concern: str
  verdict: str              # the sound model's call, e.g. 'likely fault'
  fault_probability: float  # 0.0–1.0 — how sure the model is something's wrong
  top_cause: str            # most-likely area from top_causes[0]['part'], e.g. 'brakes'
  red_items: list[str]      # names of red inspection items


# ---- keyless stand-in: returns a valid Question with NO LLM call ----
def _canned(messages: list[ModelMessage], info: AgentInfo) -> ModelResponse:
  q = {
    "text": "When does the noise happen?",
    "choices": [
      {"id": "a", "label": "Only while braking"},
      {"id": "b", "label": "On cold start, then fades"},
      {"id": "c", "label": "Constantly, rising with engine RPM"},
    ],
  }
  # structured output rides a tool call — answer the output tool directly
  return ModelResponse(parts=[ToolCallPart(info.output_tools[0].name, json.dumps(q))])


# real model = Modal-hosted Qwen2.5-14B (OpenAI-compatible); else the keyless stand-in
_QWEN_URL = os.getenv("QWEN_BASE_URL")
if _QWEN_URL:
  _MODEL = OpenAIChatModel(
    "Qwen/Qwen2.5-14B-Instruct",
    provider=OpenAIProvider(base_url=_QWEN_URL, api_key=os.getenv("QWEN_API_KEY", "modal")),
  )
else:
  _MODEL = FunctionModel(_canned)

agent = Agent(_MODEL, output_type=Question, deps_type=Deps)


@agent.system_prompt
def grounding(ctx: RunContext[Deps]) -> str:
  reds = ", ".join(ctx.deps.red_items) or "none"
  return (
    "You are a master auto-mechanic's assistant. Ask the SINGLE best multiple-choice "
    "question that would most narrow down the true cause — do not diagnose yet.\n"
    f"Customer concern: {ctx.deps.concern!r}.\n"
    # the sound model gives a verdict + a probability + a most-likely area — not the exact part:
    f"Sound model: verdict {ctx.deps.verdict!r}, fault probability "
    f"{ctx.deps.fault_probability:.0%}, most-likely area: {ctx.deps.top_cause} "
    "(it cannot name the exact part from audio — narrow that with the question).\n"
    f"Red inspection findings: {reds}.\n"
    "Give 3–4 concrete choices, each phrased as something the mechanic would observe, "
    "with a short id (a, b, c) and a label."
  )
