from __future__ import annotations

from dataclasses import dataclass

from src.traces.schema import SpanKind, TraceSpan


SPAN_CONTRACTS: dict[SpanKind, tuple[str, ...]] = {
    SpanKind.LLM: (
        "span_id",
        "timestamp",
        "run_id",
        "task_id",
        "architecture_condition",
        "agent_role",
        "span_kind",
        "event_type",
        "model_name",
        "model_provider",
        "temperature",
        "max_tokens",
        "input_tokens",
        "output_tokens",
        "latency_seconds",
        "classifier_version",
    ),
    SpanKind.TOOL: (
        "span_id",
        "timestamp",
        "run_id",
        "task_id",
        "architecture_condition",
        "agent_role",
        "span_kind",
        "event_type",
        "tool_name",
        "latency_seconds",
        "parent_span_id",
    ),
    SpanKind.GOVERNANCE: (
        "span_id",
        "timestamp",
        "run_id",
        "task_id",
        "architecture_condition",
        "agent_role",
        "span_kind",
        "event_type",
        "tool_name",
        "policy_decision",
        "policy_rule_id",
    ),
    SpanKind.INFRASTRUCTURE: (
        "span_id",
        "timestamp",
        "run_id",
        "task_id",
        "architecture_condition",
        "span_kind",
        "event_type",
    ),
}


@dataclass(frozen=True)
class ContractResult:
    valid_fraction: float
    total_required_fields: int
    missing_required_fields: int
    violations: list[dict[str, str]]


def validate_trace_contract(spans: list[TraceSpan]) -> ContractResult:
    total = 0
    missing = 0
    violations: list[dict[str, str]] = []

    for span in spans:
        data = span.model_dump()
        for field in SPAN_CONTRACTS[span.span_kind]:
            total += 1
            value = data.get(field)
            if value is None or value == "":
                missing += 1
                violations.append(
                    {
                        "span_id": span.span_id,
                        "span_kind": span.span_kind.value,
                        "missing_field": field,
                    }
                )

    valid_fraction = 1.0 if total == 0 else (total - missing) / total
    return ContractResult(valid_fraction, total, missing, violations)

