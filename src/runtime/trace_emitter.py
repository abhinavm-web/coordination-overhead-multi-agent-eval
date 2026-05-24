from __future__ import annotations

import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from src.classification.semantic_classifier import classify_span
from src.llm.client import ModelResponse
from src.traces.io import write_jsonl
from src.traces.schema import EventType, PolicyDecision, SpanKind, TraceSpan


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


class TraceEmitter:
    def __init__(self, *, run_id: str, task_id: str, architecture_condition: str) -> None:
        self.run_id = run_id
        self.task_id = task_id
        self.architecture_condition = architecture_condition
        self.spans: list[TraceSpan] = []

    def _span_id(self) -> str:
        return f"span-{uuid.uuid4().hex[:12]}"

    def emit_llm(
        self,
        *,
        agent_role: str,
        node_name: str,
        prompt_purpose: str,
        model_response: ModelResponse | None = None,
        parent_span_id: str | None = None,
        input_tokens: int = 1,
        output_tokens: int = 1,
        latency_seconds: float = 0.01,
        metadata: dict[str, Any] | None = None,
    ) -> TraceSpan:
        classification = classify_span(
            span_kind=SpanKind.LLM,
            node_name=node_name,
            agent_role=agent_role,
            prompt_purpose=prompt_purpose,
        )
        span = TraceSpan(
            span_id=self._span_id(),
            timestamp=_now(),
            span_kind=SpanKind.LLM,
            event_type=classification.event_type,
            run_id=self.run_id,
            task_id=self.task_id,
            architecture_condition=self.architecture_condition,
            agent_role=agent_role,
            node_name=node_name,
            parent_span_id=parent_span_id,
            event_purpose_rationale=classification.rationale,
            classification_confidence=classification.confidence,
            classifier_version=classification.classifier_version,
            model_name=model_response.model_name if model_response else "deterministic-offline-runner",
            model_provider=model_response.model_provider if model_response else "offline",
            model_version=model_response.model_version if model_response else "v0.1",
            temperature=model_response.temperature if model_response else 0.0,
            max_tokens=model_response.max_tokens if model_response else 2048,
            input_tokens=model_response.input_tokens if model_response else input_tokens,
            output_tokens=model_response.output_tokens if model_response else output_tokens,
            latency_seconds=model_response.latency_seconds if model_response else latency_seconds,
            metadata=metadata or {},
        )
        self.spans.append(span)
        return span

    def emit_governance(
        self,
        *,
        agent_role: str,
        tool_name: str,
        policy_decision: PolicyDecision,
        policy_rule_id: str,
        parent_span_id: str | None,
    ) -> TraceSpan:
        classification = classify_span(
            span_kind=SpanKind.GOVERNANCE,
            node_name="policy_boundary",
            agent_role=agent_role,
            tool_name=tool_name,
        )
        span = TraceSpan(
            span_id=self._span_id(),
            timestamp=_now(),
            span_kind=SpanKind.GOVERNANCE,
            event_type=EventType.GOVERNANCE,
            run_id=self.run_id,
            task_id=self.task_id,
            architecture_condition=self.architecture_condition,
            agent_role=agent_role,
            node_name="policy_boundary",
            parent_span_id=parent_span_id,
            event_purpose_rationale=classification.rationale,
            classification_confidence=classification.confidence,
            classifier_version=classification.classifier_version,
            tool_name=tool_name,
            policy_decision=policy_decision,
            policy_rule_id=policy_rule_id,
        )
        self.spans.append(span)
        return span

    def emit_tool(
        self,
        *,
        agent_role: str,
        tool_name: str,
        tool_arguments_hash: str,
        parent_span_id: str | None,
        latency_seconds: float = 0.01,
        metadata: dict[str, Any] | None = None,
    ) -> TraceSpan:
        classification = classify_span(
            span_kind=SpanKind.TOOL,
            node_name="tool_executor",
            agent_role=agent_role,
            tool_name=tool_name,
        )
        span = TraceSpan(
            span_id=self._span_id(),
            timestamp=_now(),
            span_kind=SpanKind.TOOL,
            event_type=EventType.TOOL_EXECUTION,
            run_id=self.run_id,
            task_id=self.task_id,
            architecture_condition=self.architecture_condition,
            agent_role=agent_role,
            node_name="tool_executor",
            parent_span_id=parent_span_id,
            event_purpose_rationale=classification.rationale,
            classification_confidence=classification.confidence,
            classifier_version=classification.classifier_version,
            tool_name=tool_name,
            tool_arguments_hash=tool_arguments_hash,
            latency_seconds=latency_seconds,
            metadata=metadata or {},
        )
        self.spans.append(span)
        return span

    def emit_infrastructure_error(
        self,
        *,
        error_type: str,
        error_source: str,
        agent_role: str = "runtime",
        parent_span_id: str | None = None,
    ) -> TraceSpan:
        span = TraceSpan(
            span_id=self._span_id(),
            timestamp=_now(),
            span_kind=SpanKind.INFRASTRUCTURE,
            event_type=EventType.INFRASTRUCTURE,
            run_id=self.run_id,
            task_id=self.task_id,
            architecture_condition=self.architecture_condition,
            agent_role=agent_role,
            parent_span_id=parent_span_id,
            error_type=error_type,
            error_source=error_source,
        )
        self.spans.append(span)
        return span

    def write(self, path: Path) -> None:
        write_jsonl(path, [span.model_dump(mode="json") for span in self.spans])
