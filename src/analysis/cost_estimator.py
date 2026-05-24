from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from src.traces.io import load_spans
from src.traces.schema import SpanKind, TraceSpan


GEMINI_25_FLASH_STANDARD = {
    "input_per_million": 0.30,
    "output_per_million": 2.50,
}


@dataclass(frozen=True)
class CostEstimate:
    runs_observed: int
    llm_calls_observed: int
    input_tokens_observed: int
    output_tokens_observed: int
    observed_cost_usd: float
    avg_input_tokens_per_run: float
    avg_output_tokens_per_run: float
    avg_cost_per_run_usd: float
    projected_runs: int
    projected_cost_usd: float


def estimate_cost_from_spans(
    spans: list[TraceSpan],
    *,
    projected_runs: int,
    input_per_million: float = GEMINI_25_FLASH_STANDARD["input_per_million"],
    output_per_million: float = GEMINI_25_FLASH_STANDARD["output_per_million"],
) -> CostEstimate:
    llm_spans = [span for span in spans if span.span_kind == SpanKind.LLM]
    run_ids = {span.run_id for span in spans}
    input_tokens = sum(span.input_tokens or 0 for span in llm_spans)
    output_tokens = sum(span.output_tokens or 0 for span in llm_spans)
    observed_cost = (input_tokens / 1_000_000 * input_per_million) + (
        output_tokens / 1_000_000 * output_per_million
    )
    runs_observed = len(run_ids)
    avg_input = input_tokens / runs_observed if runs_observed else 0.0
    avg_output = output_tokens / runs_observed if runs_observed else 0.0
    avg_cost = observed_cost / runs_observed if runs_observed else 0.0
    return CostEstimate(
        runs_observed=runs_observed,
        llm_calls_observed=len(llm_spans),
        input_tokens_observed=input_tokens,
        output_tokens_observed=output_tokens,
        observed_cost_usd=round(observed_cost, 6),
        avg_input_tokens_per_run=round(avg_input, 2),
        avg_output_tokens_per_run=round(avg_output, 2),
        avg_cost_per_run_usd=round(avg_cost, 6),
        projected_runs=projected_runs,
        projected_cost_usd=round(avg_cost * projected_runs, 4),
    )


def load_spans_from_runs(runs_dir: Path, *, model_provider: str | None = None) -> list[TraceSpan]:
    spans: list[TraceSpan] = []
    for trace_path in sorted(runs_dir.glob("*/traces.jsonl")):
        run_spans = load_spans(trace_path)
        if model_provider and not any(span.model_provider == model_provider for span in run_spans):
            continue
        spans.extend(run_spans)
    return spans

