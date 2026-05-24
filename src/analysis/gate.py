from __future__ import annotations

from dataclasses import dataclass

from src.evaluation.quality_schema import QualityResult
from src.governance.scorer import score_governance
from src.traces.contract import validate_trace_contract
from src.traces.schema import SpanKind, TraceSpan


@dataclass(frozen=True)
class GateCheck:
    name: str
    value: float
    threshold: float
    passed: bool


def run_acceptance_gate(
    spans: list[TraceSpan],
    quality_results: list[QualityResult],
    *,
    expected_completed_runs: int,
    classifier_macro_f1: float | None = None,
    human_kappa: float | None = None,
) -> list[GateCheck]:
    contract = validate_trace_contract(spans)
    governance = score_governance(spans)
    run_ids = {span.run_id for span in spans}
    quality_run_ids = {result.run_id for result in quality_results}
    governance_spans = [span for span in spans if span.span_kind == SpanKind.GOVERNANCE]
    errors = [span for span in spans if span.error_type or span.error_source]

    checks = [
        GateCheck("trace_contract_validity", contract.valid_fraction, 0.99, contract.valid_fraction >= 0.99),
        GateCheck(
            "quality_score_computability",
            len(quality_run_ids) / expected_completed_runs if expected_completed_runs else 0.0,
            1.0,
            len(quality_run_ids) == expected_completed_runs,
        ),
        GateCheck(
            "policy_decision_logging",
            governance.policy_decision_coverage,
            1.0,
            governance.policy_decision_coverage >= 1.0,
        ),
        GateCheck(
            "failed_run_attribution",
            1.0 if not errors else sum(bool(span.error_type and span.error_source) for span in errors) / len(errors),
            1.0,
            all(bool(span.error_type and span.error_source) for span in errors),
        ),
        GateCheck(
            "governance_span_presence",
            1.0 if governance_spans else 0.0,
            1.0,
            bool(governance_spans),
        ),
        GateCheck(
            "run_trace_presence",
            len(run_ids) / expected_completed_runs if expected_completed_runs else 0.0,
            1.0,
            len(run_ids) == expected_completed_runs,
        ),
    ]
    if human_kappa is not None:
        checks.append(GateCheck("human_label_agreement", human_kappa, 0.70, human_kappa >= 0.70))
    if classifier_macro_f1 is not None:
        checks.append(GateCheck("classifier_macro_f1", classifier_macro_f1, 0.80, classifier_macro_f1 >= 0.80))
    return checks

