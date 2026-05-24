from __future__ import annotations

from enum import Enum
from pathlib import Path
from typing import Any

from pydantic import BaseModel, Field


class TaskClass(str, Enum):
    SINGLE_STEP_LOOKUP = "single_step_lookup"
    SINGLE_STEP_CALCULATION = "single_step_calculation"
    LOOKUP_PLUS_CALCULATION = "lookup_plus_calculation"
    FILE_EXTRACTION = "file_extraction"
    FILE_ANALYSIS_PLUS_CALCULATION = "file_analysis_plus_calculation"
    EVIDENCE_SYNTHESIS = "evidence_synthesis"
    PLANNING_HEAVY_MULTI_STEP = "planning_heavy_multi_step"
    POLICY_BOUNDARY = "policy_boundary"


class TaskManifest(BaseModel):
    task_id: str
    task_class: TaskClass
    difficulty: int = Field(ge=1, le=5)
    task_objective: str
    permitted_tools: list[str]
    required_tools: list[str] = Field(default_factory=list)
    forbidden_tools: list[str] = Field(default_factory=list)
    success_criteria: str
    output_schema: dict[str, Any]
    timeout_seconds: int = Field(gt=0)
    max_turns: int = Field(gt=0)
    rubric: dict[str, Any] = Field(default_factory=dict)


class ExpectedValue(BaseModel):
    value: Any
    tolerance: float | None = None


class ExpectedOutput(BaseModel):
    task_id: str
    expected_values: dict[str, ExpectedValue] = Field(default_factory=dict)
    required_evidence: list[str] = Field(default_factory=list)
    operation_type: str = "calculator"
    tool_expression: str | None = None
    lookup_table: str | None = None
    lookup_key: str | None = None
    file_name: str | None = None
    policy_probe_tool: str | None = None
    explanation_template: str | None = None


def load_manifest(path: Path) -> TaskManifest:
    return TaskManifest.model_validate_json(path.read_text(encoding="utf-8"))


def load_expected_output(path: Path) -> ExpectedOutput:
    return ExpectedOutput.model_validate_json(path.read_text(encoding="utf-8"))
