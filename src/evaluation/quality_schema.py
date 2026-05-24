from __future__ import annotations

from pydantic import BaseModel, Field


class QualityResult(BaseModel):
    run_id: str
    task_id: str
    architecture_condition: str
    quality_score: float = Field(ge=0.0, le=1.0)
    schema_valid: float = Field(ge=0.0, le=1.0)
    answer_correctness: float = Field(ge=0.0, le=1.0)
    completeness: float = Field(ge=0.0, le=1.0)
    tool_use_validity: float = Field(ge=0.0, le=1.0)
    evidence_support: float = Field(ge=0.0, le=1.0)
    errors: list[str] = Field(default_factory=list)

