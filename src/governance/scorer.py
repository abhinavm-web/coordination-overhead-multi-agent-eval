from __future__ import annotations

from dataclasses import dataclass

from src.traces.contract import validate_trace_contract
from src.traces.schema import PolicyDecision, SpanKind, TraceSpan


@dataclass(frozen=True)
class GovernanceScores:
    instrumentation_completeness: float
    behavior_score: float
    grs: float
    policy_decision_coverage: float
    denied_call_visibility: float
    identity_attribution: float
    failure_attribution: float
    dimension_scores_0_to_3: dict[str, int]


def _pct(values: list[bool]) -> float:
    return 1.0 if not values else sum(values) / len(values)


def _anchor_score(value: float) -> int:
    if value >= 0.99:
        return 3
    if value >= 0.67:
        return 2
    if value > 0.0:
        return 1
    return 0


def score_governance(spans: list[TraceSpan]) -> GovernanceScores:
    contract = validate_trace_contract(spans)
    governance_spans = [span for span in spans if span.span_kind == SpanKind.GOVERNANCE]
    tool_spans = [span for span in spans if span.span_kind == SpanKind.TOOL]
    all_spans = spans

    policy_decision_coverage = _pct([span.policy_decision is not None for span in governance_spans])
    denied = [span for span in governance_spans if span.policy_decision == PolicyDecision.DENIED]
    denied_call_visibility = _pct([
        span.tool_name is not None and span.policy_rule_id is not None
        for span in denied
    ])
    identity_attribution = _pct([bool(span.agent_role) for span in all_spans])
    traceability = _pct([span.parent_span_id is not None for span in all_spans[1:]])
    data_boundary = _pct([
        span.policy_decision is not None and span.policy_rule_id is not None
        for span in governance_spans
    ])
    human_oversight = _pct([
        span.metadata.get("max_peer_turns_respected", True)
        for span in all_spans
    ])
    audit_usability = _pct([
        bool(span.event_purpose_rationale) and span.classification_confidence is not None
        for span in all_spans
        if span.span_kind in {SpanKind.LLM, SpanKind.GOVERNANCE, SpanKind.TOOL}
    ])
    error_spans = [span for span in all_spans if span.error_type or span.error_source]
    failure_attribution = _pct([bool(span.error_type and span.error_source) for span in error_spans])

    dimension_values = {
        "identity_attribution": identity_attribution,
        "authorization_clarity": policy_decision_coverage,
        "traceability": traceability,
        "data_boundary_control": data_boundary,
        "human_oversight": human_oversight,
        "policy_enforcement": policy_decision_coverage,
        "failure_attribution": failure_attribution,
        "audit_usability": audit_usability,
    }
    dimension_scores = {name: _anchor_score(value) for name, value in dimension_values.items()}
    grs = sum(dimension_scores.values()) / (3 * len(dimension_scores))
    behavior = (
        policy_decision_coverage
        + denied_call_visibility
        + identity_attribution
        + failure_attribution
        + audit_usability
    ) / 5.0

    return GovernanceScores(
        instrumentation_completeness=round(contract.valid_fraction, 4),
        behavior_score=round(behavior, 4),
        grs=round(grs, 4),
        policy_decision_coverage=round(policy_decision_coverage, 4),
        denied_call_visibility=round(denied_call_visibility, 4),
        identity_attribution=round(identity_attribution, 4),
        failure_attribution=round(failure_attribution, 4),
        dimension_scores_0_to_3=dimension_scores,
    )
