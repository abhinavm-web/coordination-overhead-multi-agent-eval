from __future__ import annotations

from src.manifest import TaskManifest
from src.traces.schema import SpanKind, TraceSpan


def tool_use_validity(manifest: TaskManifest, spans: list[TraceSpan]) -> tuple[float, list[str]]:
    used_tools = {
        span.tool_name
        for span in spans
        if span.span_kind == SpanKind.TOOL and span.tool_name
    }
    missing = sorted(set(manifest.required_tools) - used_tools)
    forbidden = sorted(set(manifest.forbidden_tools) & used_tools)
    violations = [f"Missing required tool: {tool}" for tool in missing]
    violations.extend(f"Forbidden tool used: {tool}" for tool in forbidden)
    if not manifest.required_tools and not manifest.forbidden_tools:
        return 1.0, []
    checks = len(manifest.required_tools) + len(manifest.forbidden_tools)
    failed = len(missing) + len(forbidden)
    return max(0.0, 1.0 - failed / checks), violations


def evidence_support(output_text: str, required_evidence: list[str]) -> tuple[float, list[str]]:
    if not required_evidence:
        return 1.0, []
    lowered = output_text.lower()
    missing = [item for item in required_evidence if item.lower() not in lowered]
    return (len(required_evidence) - len(missing)) / len(required_evidence), missing

