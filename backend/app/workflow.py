from dataclasses import dataclass, field

from pydantic import BaseModel
from pydantic_graph import GraphBuilder
from pydantic_graph.step import StepContext
from sqlalchemy.ext.asyncio import AsyncSession

from .agent import Question, agent
from .db import get_or_404
from .estimates import Estimate, estimate_for
from .grounding import build_deps
from .models import RepairOrder, ChatSession

QUESTION_TURNS = 2

class RecommendationCard(BaseModel):
  summary: str
  estimate: Estimate | None        # real RepairPal estimate: itemized NAPA parts + price range

async def build_recommendation(session: AsyncSession, repair_order_id: int) -> RecommendationCard:
  """The final turn — a REAL RepairPal estimate (itemized NAPA parts + photos + price range)
  for the RO's primary job. Grounded data, not an LLM guess."""
  ro = await get_or_404(session, RepairOrder, repair_order_id, "repair order")
  est = estimate_for(ro.ro_number)
  if est is None:
    return RecommendationCard(summary="No itemized estimate is on file for this repair.", estimate=None)
  return RecommendationCard(
    summary=f"Based on the complaint and inspection, here’s the estimate for {est.operation}:",
    estimate=est,
  )

@dataclass
class WorkflowDeps:
  session: AsyncSession

@dataclass
class DiagState:
  repair_order_id: int
  answers: list[str] = field(default_factory=list)


_g = GraphBuilder(
  state_type=DiagState, deps_type=WorkflowDeps,
  output_type=Question | RecommendationCard,  # type: ignore[arg-type]  # union works at runtime; stub is over-strict
)


@_g.step
async def turn(ctx: StepContext[DiagState, WorkflowDeps, None]) -> Question | RecommendationCard:
  """One workflow turn: ask the next question, or — once we have enough answers — recommend."""
  s = ctx.state
  if len(s.answers) >= QUESTION_TURNS:
    return await build_recommendation(ctx.deps.session, s.repair_order_id)    # computed, grounded
  deps = await build_deps(ctx.deps.session, s.repair_order_id)
  prompt = f"TURN {len(s.answers)}. Ask the next question. Prior answers: {s.answers}."
  return (await agent.run(prompt, deps=deps)).output                          # Pydantic AI asks


_g.add(
  _g.edge_from(_g.start_node).to(turn),     # start → turn
  _g.edge_from(turn).to(_g.end_node),       # turn  → end
)
workflow = _g.build()

async def next_turn(session: AsyncSession, session_id: int, answer: str | None) -> Question | RecommendationCard:
  cs = await get_or_404(session, ChatSession, session_id, "chat session")
  answers = list(cs.state.get("answers", []))
  if answer is not None:
    answers.append(answer)

  state = DiagState(repair_order_id=cs.repair_order_id, answers=answers)
  result = await workflow.run(state=state, deps=WorkflowDeps(session))   # starts at start_node

  cs.state = {"answers": answers}
  await session.commit()
  return result