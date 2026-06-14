"""The agent's structured-output contract — verified without hitting a real LLM.

`agent.override(model=TestModel())` swaps in a deterministic model that satisfies the
declared `output_type`, so this proves the grounding + typed `Question` contract offline.
"""
from pydantic_ai.models.test import TestModel

from app.agent import Deps, Question, agent

DEPS = Deps(
  concern="grinding when braking",
  verdict="likely fault",
  fault_probability=0.82,
  top_cause="brakes",
  red_items=["Front brake pads"],
)


async def test_agent_returns_typed_question():
  with agent.override(model=TestModel()):
    result = await agent.run("Ask the single best next diagnostic question.", deps=DEPS)
  q = result.output
  assert isinstance(q, Question)
  assert isinstance(q.text, str)
  assert isinstance(q.choices, list)
  for c in q.choices:
    assert c.id and c.label


async def test_grounding_prompt_uses_deps():
  # the dynamic system prompt must weave the grounded facts in (concern + top cause + red items)
  with agent.override(model=TestModel()):
    async with agent.run_stream("x", deps=DEPS) as run:
      msgs = run.all_messages()
  system = " ".join(
    str(getattr(p, "content", "")) for m in msgs for p in getattr(m, "parts", [])
    if p.__class__.__name__ == "SystemPromptPart"
  )
  assert "grinding when braking" in system
  assert "brakes" in system
  assert "Front brake pads" in system
