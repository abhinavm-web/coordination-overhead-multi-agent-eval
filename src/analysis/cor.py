from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

from src.traces.schema import EventType, SpanKind, TraceSpan


WeightType = Literal["tokens", "latency", "span_count"]


@dataclass(frozen=True)
class CorResult:
    run_id: str
    task_id: str
    architecture_condition: str
    alpha: float
    weight_type: WeightType
    cor: float
    coordination_weight: float
    hybrid_weight: float
    total_weight: float


def _span_weight(span: TraceSpan, weight_type: WeightType) -> float:
    if weight_type == "tokens":
        return float((span.input_tokens or 0) + (span.output_tokens or 0)) or 1.0
    if weight_type == "latency":
        return float(span.latency_seconds or 0.0) or 1.0
    return 1.0


def compute_cor(spans: list[TraceSpan], weight_type: WeightType = "tokens", alpha: float = 0.5) -> CorResult:
    metered = [
        span for span in spans
        if span.span_kind in {SpanKind.LLM, SpanKind.TOOL}
        or span.event_type in {
            EventType.TASK_DIRECT,
            EventType.COORDINATION,
            EventType.HYBRID_TASK_COORDINATION,
        }
    ]
    if not metered:
        raise ValueError("Cannot compute COR without metered spans")

    total = sum(_span_weight(span, weight_type) for span in metered)
    coordination = sum(
        _span_weight(span, weight_type)
        for span in metered
        if span.event_type == EventType.COORDINATION
    )
    hybrid = sum(
        _span_weight(span, weight_type)
        for span in metered
        if span.event_type == EventType.HYBRID_TASK_COORDINATION
    )
    first = metered[0]
    cor = (coordination + alpha * hybrid) / total if total else 0.0
    return CorResult(
        run_id=first.run_id,
        task_id=first.task_id,
        architecture_condition=first.architecture_condition,
        alpha=alpha,
        weight_type=weight_type,
        cor=round(cor, 6),
        coordination_weight=round(coordination, 4),
        hybrid_weight=round(hybrid, 4),
        total_weight=round(total, 4),
    )


def alpha_sensitivity(spans: list[TraceSpan], weight_type: WeightType = "tokens") -> list[CorResult]:
    return [compute_cor(spans, weight_type=weight_type, alpha=alpha) for alpha in (0.25, 0.5, 0.75)]

