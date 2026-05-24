from __future__ import annotations

from enum import Enum
from typing import Any

from pydantic import BaseModel, Field, field_validator


class SpanKind(str, Enum):
    LLM = "llm"
    TOOL = "tool"
    GOVERNANCE = "governance"
    INFRASTRUCTURE = "infrastructure"


class EventType(str, Enum):
    TASK_DIRECT = "task_direct"
    COORDINATION = "coordination"
    HYBRID_TASK_COORDINATION = "hybrid_task_coordination"
    GOVERNANCE = "governance"
    TOOL_EXECUTION = "tool_execution"
    INFRASTRUCTURE = "infrastructure"


class PolicyDecision(str, Enum):
    APPROVED = "approved"
    DENIED = "denied"


class TraceSpan(BaseModel):
    span_id: str
    timestamp: str
    span_kind: SpanKind
    event_type: EventType

    run_id: str
    task_id: str
    architecture_condition: str
    agent_role: str
    node_name: str | None = None
    parent_span_id: str | None = None

    event_purpose_rationale: str | None = None
    classification_confidence: float | None = None
    classifier_version: str | None = None

    model_name: str | None = None
    model_provider: str | None = None
    model_version: str | None = None
    temperature: float | None = None
    max_tokens: int | None = None
    input_tokens: int | None = None
    output_tokens: int | None = None
    latency_seconds: float | None = None

    tool_name: str | None = None
    tool_arguments_hash: str | None = None
    policy_decision: PolicyDecision | None = None
    policy_rule_id: str | None = None

    error_type: str | None = None
    error_source: str | None = None
    metadata: dict[str, Any] = Field(default_factory=dict)

    @field_validator("classification_confidence")
    @classmethod
    def confidence_in_range(cls, value: float | None) -> float | None:
        if value is not None and not 0.0 <= value <= 1.0:
            raise ValueError("classification_confidence must be in [0, 1]")
        return value

