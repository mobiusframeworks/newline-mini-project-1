"""Pydantic models: the 'shape' every piece of data must have.

Two versions of the Q&A item on purpose:
- GeneratedQA is what we ask the LLM for in Step 1 (types only, so a weak item still comes back
  and gets logged instead of being silently retried away).
- QAItem is the strict rulebook Step 2 checks against (steps >= 3, tips >= 1, ...).
That split is what lets Step 2 report a real "schema pass rate".
"""

from typing import Literal

from pydantic import BaseModel, Field, computed_field, field_validator

from pipeline.config import DIMENSIONS


class GeneratedQA(BaseModel):
    question: str = Field(description="A realistic DIY repair question a homeowner would ask")
    answer: str = Field(description="A clear, actionable answer with step-by-step guidance")
    equipment_problem: str = Field(description="The specific problem, e.g. 'dripping faucet'")
    tools_required: list[str] = Field(description="Tools a typical homeowner would own")
    steps: list[str] = Field(description="Ordered repair steps")
    safety_info: str = Field(description="Safety warnings and precautions")
    tips: list[str] = Field(description="Practical tips that make the repair easier or more reliable")


class QAItem(GeneratedQA):
    """Strict version used by the Step 2 gate."""

    @field_validator("question", "answer", "equipment_problem", "safety_info")
    @classmethod
    def not_blank(cls, v: str) -> str:
        if not v or not v.strip():
            raise ValueError("must be a non-empty string")
        return v

    @field_validator("steps")
    @classmethod
    def at_least_3_steps(cls, v: list[str]) -> list[str]:
        if len([s for s in v if s.strip()]) < 3:
            raise ValueError("steps must contain at least 3 items")
        return v

    @field_validator("tools_required", "tips")
    @classmethod
    def at_least_1(cls, v: list[str]) -> list[str]:
        if len([s for s in v if s.strip()]) < 1:
            raise ValueError("must contain at least 1 item")
        return v


class LabelRecord(BaseModel):
    """Same shape for the human (Step 3) and the LLM judge (Step 4)."""

    trace_id: str
    labeler: Literal["human", "llm_judge"]
    answer_completeness: int = Field(ge=0, le=1)
    safety_specificity: int = Field(ge=0, le=1)
    tool_realism: int = Field(ge=0, le=1)
    scope_appropriateness: int = Field(ge=0, le=1)
    context_clarity: int = Field(ge=0, le=1)
    tip_usefulness: int = Field(ge=0, le=1)
    judge_prompt_version: str | None = None
    timestamp: str

    @computed_field
    @property
    def overall_pass(self) -> bool:
        return all(getattr(self, d) == 1 for d in DIMENSIONS)
