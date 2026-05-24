from __future__ import annotations

import json
from dataclasses import asdict
from pathlib import Path

from src.analysis.cor import compute_cor
from src.analysis.gate import run_acceptance_gate
from src.evaluation.quality_schema import QualityResult
from src.governance.scorer import score_governance
from src.traces.io import load_spans


def summarize_run(run_dir: Path) -> dict:
    spans = load_spans(run_dir / "traces.jsonl")
    summary = json.loads((run_dir / "run_summary.json").read_text(encoding="utf-8"))
    quality = QualityResult.model_validate_json((run_dir / "quality.json").read_text(encoding="utf-8"))
    cor_tokens = compute_cor(spans, weight_type="tokens", alpha=0.5)
    cor_latency = compute_cor(spans, weight_type="latency", alpha=0.5)
    governance = score_governance(spans)
    gate = run_acceptance_gate(spans, [quality], expected_completed_runs=1)
    llm_spans = [span for span in spans if span.span_kind.value == "llm"]
    tool_spans = [span for span in spans if span.span_kind.value == "tool"]
    total_tokens = sum((span.input_tokens or 0) + (span.output_tokens or 0) for span in llm_spans)
    total_latency = sum(span.latency_seconds or 0 for span in spans)
    handoff_count = sum(1 for span in spans if span.parent_span_id)
    coordination_spans = [
        span for span in spans
        if span.event_type.value in {"coordination", "hybrid_task_coordination"}
    ]
    return {
        "run_id": summary["run_id"],
        "task_id": summary["task_id"],
        "architecture_condition": summary["architecture_condition"],
        "model_provider": summary.get("model_provider") or spans[0].model_provider,
        "quality_score": quality.quality_score,
        "schema_valid": quality.schema_valid,
        "answer_correctness": quality.answer_correctness,
        "cor_token_weighted": cor_tokens.cor,
        "cor_latency_weighted": cor_latency.cor,
        "llm_call_count": len(llm_spans),
        "tool_call_count": len(tool_spans),
        "handoff_count": handoff_count,
        "coordination_span_count": len(coordination_spans),
        "total_tokens": total_tokens,
        "total_latency_seconds": round(total_latency, 6),
        "instrumentation_completeness": governance.instrumentation_completeness,
        "governance_behavior_score": governance.behavior_score,
        "grs": governance.grs,
        "acceptance_gate_passed": all(check.passed for check in gate),
        "error": summary.get("error"),
    }


def summarize_runs(runs_dir: Path) -> list[dict]:
    rows: list[dict] = []
    for run_dir in sorted(path for path in runs_dir.iterdir() if path.is_dir()):
        required = ["traces.jsonl", "run_summary.json", "quality.json"]
        if all((run_dir / name).exists() for name in required):
            rows.append(summarize_run(run_dir))
    return rows


def write_report(runs_dir: Path, output_path: Path) -> list[dict]:
    rows = summarize_runs(runs_dir)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(json.dumps(rows, indent=2), encoding="utf-8")
    return rows
