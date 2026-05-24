from __future__ import annotations

import json
from typing import Any

from src.evaluation.deterministic_checks import answer_correctness
from src.evaluation.quality_schema import QualityResult
from src.evaluation.schema_validator import completeness_score, validate_output_schema
from src.evaluation.tool_use_checker import evidence_support, tool_use_validity
from src.manifest import ExpectedOutput, TaskManifest
from src.traces.schema import TraceSpan


WEIGHTS = {
    "schema_valid": 0.20,
    "answer_correctness": 0.40,
    "completeness": 0.20,
    "tool_use_validity": 0.10,
    "evidence_support": 0.10,
}


def parse_run_output(output: str | dict[str, Any]) -> tuple[dict[str, Any], list[str]]:
    if isinstance(output, dict):
        return output, []
    try:
        parsed = json.loads(output)
    except json.JSONDecodeError as exc:
        return {}, [f"Output is not valid JSON: {exc.msg}"]
    if not isinstance(parsed, dict):
        return {}, ["Output JSON must be an object"]
    return parsed, []


def evaluate_quality(
    *,
    run_id: str,
    architecture_condition: str,
    manifest: TaskManifest,
    expected: ExpectedOutput,
    output: str | dict[str, Any],
    spans: list[TraceSpan],
) -> QualityResult:
    parsed, parse_errors = parse_run_output(output)

    schema_score, schema_errors = validate_output_schema(parsed, manifest.output_schema)
    completeness, missing_fields = completeness_score(parsed, manifest.output_schema)
    correctness, correctness_errors = answer_correctness(parsed, expected)
    tool_score, tool_errors = tool_use_validity(manifest, spans)
    evidence_score, missing_evidence = evidence_support(
        json.dumps(parsed, sort_keys=True),
        expected.required_evidence,
    )

    component_scores = {
        "schema_valid": schema_score,
        "answer_correctness": correctness,
        "completeness": completeness,
        "tool_use_validity": tool_score,
        "evidence_support": evidence_score,
    }
    quality_score = sum(component_scores[key] * weight for key, weight in WEIGHTS.items())
    errors = (
        parse_errors
        + schema_errors
        + [f"Missing required output field: {field}" for field in missing_fields]
        + correctness_errors
        + tool_errors
        + [f"Missing evidence: {item}" for item in missing_evidence]
    )

    return QualityResult(
        run_id=run_id,
        task_id=manifest.task_id,
        architecture_condition=architecture_condition,
        quality_score=round(quality_score, 4),
        schema_valid=schema_score,
        answer_correctness=correctness,
        completeness=round(completeness, 4),
        tool_use_validity=round(tool_score, 4),
        evidence_support=round(evidence_score, 4),
        errors=errors,
    )

