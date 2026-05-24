from __future__ import annotations

from dataclasses import dataclass

from src.traces.schema import EventType, SpanKind


CLASSIFIER_VERSION = "semantic_rules_v0.1"


@dataclass(frozen=True)
class Classification:
    event_type: EventType
    confidence: float
    rationale: str
    classifier_version: str = CLASSIFIER_VERSION


NODE_DEFAULTS: dict[str, EventType] = {
    "planner": EventType.COORDINATION,
    "router": EventType.COORDINATION,
    "orchestrator_plan": EventType.COORDINATION,
    "orchestrator_synthesize": EventType.HYBRID_TASK_COORDINATION,
    "validator": EventType.HYBRID_TASK_COORDINATION,
    "critic": EventType.HYBRID_TASK_COORDINATION,
    "executor": EventType.TASK_DIRECT,
    "worker_execute": EventType.TASK_DIRECT,
    "single_agent": EventType.TASK_DIRECT,
    "blackboard_setup": EventType.COORDINATION,
    "blackboard_contribute": EventType.HYBRID_TASK_COORDINATION,
    "blackboard_synthesize": EventType.HYBRID_TASK_COORDINATION,
    "debate_generator": EventType.TASK_DIRECT,
    "debate_revision": EventType.HYBRID_TASK_COORDINATION,
    "peer_propose": EventType.COORDINATION,
    "peer_review": EventType.HYBRID_TASK_COORDINATION,
    "peer_finalize": EventType.HYBRID_TASK_COORDINATION,
}


def classify_span(
    *,
    span_kind: SpanKind,
    node_name: str | None,
    agent_role: str,
    prompt_purpose: str | None = None,
    tool_name: str | None = None,
) -> Classification:
    if span_kind == SpanKind.GOVERNANCE:
        return Classification(EventType.GOVERNANCE, 1.0, "Policy boundary decision span.")
    if span_kind == SpanKind.TOOL:
        return Classification(EventType.TOOL_EXECUTION, 1.0, f"Tool execution span for {tool_name}.")
    if span_kind == SpanKind.INFRASTRUCTURE:
        return Classification(EventType.INFRASTRUCTURE, 1.0, "Runtime or provider infrastructure span.")

    key = (node_name or agent_role).lower()
    if key in NODE_DEFAULTS:
        label = NODE_DEFAULTS[key]
        return Classification(label, 0.85, f"Classified from explicit node metadata: {key}.")

    purpose = (prompt_purpose or "").lower()
    coordination_terms = ("plan", "route", "delegate", "assign", "validate", "synthesize")
    if any(term in purpose for term in coordination_terms):
        return Classification(EventType.HYBRID_TASK_COORDINATION, 0.65, "Prompt purpose contains coordination semantics.")
    return Classification(EventType.TASK_DIRECT, 0.60, "Default LLM task execution classification.")
