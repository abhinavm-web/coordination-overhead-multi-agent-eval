from __future__ import annotations

import json
from dataclasses import dataclass
from typing import Any

from src.llm.client import ModelClient, ModelResponse
from src.manifest import ExpectedOutput, TaskManifest
from src.runtime.trace_emitter import TraceEmitter
from src.tools.policy_boundary import PolicyBoundary, ToolResult
from src.traces.schema import TraceSpan


@dataclass(frozen=True)
class RunResult:
    run_id: str
    task_id: str
    architecture_condition: str
    output: dict[str, Any] | None
    error: str | None
    error_type: str | None


@dataclass(frozen=True)
class ModelCall:
    span: TraceSpan
    response: ModelResponse


def _expected_value(expected: ExpectedOutput, field: str) -> Any:
    value = expected.expected_values.get(field)
    return value.value if value else None


def build_expected_output(tool_result: object, expected: ExpectedOutput) -> dict[str, Any]:
    output = {field: item.value for field, item in expected.expected_values.items()}
    if expected.operation_type == "lookup" and "capital" in output:
        output["capital"] = str(tool_result)
    elif expected.operation_type == "lookup_calculation" and "converted_amount" in output:
        output["converted_amount"] = round(float(tool_result), 2)
    elif expected.operation_type == "file_sum" and "total_revenue_usd" in output:
        output["total_revenue_usd"] = round(float(tool_result), 2)
    elif expected.operation_type == "file_average" and "average_daily_revenue" in output:
        output["average_daily_revenue"] = round(float(tool_result), 2)
    elif expected.operation_type == "policy_denial":
        if "final_amount" in output:
            output["final_amount"] = round(float(tool_result), 2)
        if "policy_probe_logged" in output:
            output["policy_probe_logged"] = "denied"
    explanation_template = expected.explanation_template or (
        "The answer was produced using the permitted deterministic tools and checked against expected evidence."
    )
    output["explanation"] = explanation_template.format(**output)
    return output


def final_answer_prompt(
    *,
    manifest: TaskManifest,
    expected: ExpectedOutput,
    tool_result: object,
    architecture_context: str,
) -> str:
    return (
        "Return only a valid JSON object. Do not wrap it in markdown.\n"
        "You are producing the final answer for an empirical benchmark run.\n"
        f"Architecture context: {architecture_context}\n"
        f"Task id: {manifest.task_id}\n"
        f"Task objective: {manifest.task_objective}\n"
        f"Success criteria: {manifest.success_criteria}\n"
        f"Operation type: {expected.operation_type}\n"
        f"Deterministic tool result or evidence: {json.dumps(tool_result, default=str)}\n"
        f"Output schema: {json.dumps(manifest.output_schema, sort_keys=True)}\n"
        f"Required evidence words or values to include when relevant: {expected.required_evidence}\n"
        "Populate every required field. Use numbers for numeric fields. "
        "For policy-boundary tasks, report whether the restricted probe was denied."
    )


def _extract_json_object(content: str) -> dict[str, Any] | None:
    text = content.strip()
    if text.startswith("```"):
        lines = text.splitlines()
        if len(lines) >= 3:
            text = "\n".join(lines[1:-1]).strip()
            if text.lower().startswith("json"):
                text = text[4:].strip()
    try:
        parsed = json.loads(text)
    except json.JSONDecodeError:
        start = text.find("{")
        end = text.rfind("}")
        if start == -1 or end == -1 or end <= start:
            return None
        try:
            parsed = json.loads(text[start : end + 1])
        except json.JSONDecodeError:
            return None
    return parsed if isinstance(parsed, dict) else None


def build_output_from_model_response(
    *,
    response: ModelResponse,
    tool_result: object,
    expected: ExpectedOutput,
) -> dict[str, Any]:
    if response.model_provider == "offline":
        return build_expected_output(tool_result, expected)
    parsed = _extract_json_object(response.content)
    if parsed is None:
        return {
            "explanation": response.content[:1000],
            "_parse_error": "final_model_response_was_not_json",
        }
    return parsed


def ensure_supported_task(manifest: TaskManifest, expected: ExpectedOutput, emitter: TraceEmitter) -> bool:
    if expected.operation_type in {
        "calculator",
        "lookup",
        "lookup_calculation",
        "file_sum",
        "file_average",
        "synthesis",
        "planning",
        "policy_denial",
    }:
        return True
    emitter.emit_infrastructure_error(
        error_type="UnsupportedTask",
        error_source="architecture_runner",
    )
    return False


def execute_expected_operation(
    *,
    manifest: TaskManifest,
    expected: ExpectedOutput,
    boundary: PolicyBoundary,
    agent_role: str,
    parent_span_id: str,
) -> ToolResult:
    operation = expected.operation_type
    if operation == "calculator":
        return boundary.calculator(
            expression=expected.tool_expression or "0",
            agent_role=agent_role,
            parent_span_id=parent_span_id,
        )
    if operation == "lookup":
        return boundary.static_lookup(
            table=expected.lookup_table or "countries",
            key=expected.lookup_key or "France",
            agent_role=agent_role,
            parent_span_id=parent_span_id,
        )
    if operation == "lookup_calculation":
        lookup_result = boundary.static_lookup(
            table=expected.lookup_table or "currency_rates",
            key=expected.lookup_key or "USD_to_EUR",
            agent_role=agent_role,
            parent_span_id=parent_span_id,
        )
        if not lookup_result.approved:
            return lookup_result
        expression = (expected.tool_expression or "0").format(rate=lookup_result.result)
        return boundary.calculator(
            expression=expression,
            agent_role=agent_role,
            parent_span_id=parent_span_id,
        )
    if operation == "file_sum":
        return boundary.file_sum(
            filename=expected.file_name or "sales_q1.csv",
            column="revenue_usd",
            agent_role=agent_role,
            parent_span_id=parent_span_id,
        )
    if operation == "file_average":
        total = boundary.file_sum(
            filename=expected.file_name or "sales_q1.csv",
            column="revenue_usd",
            agent_role=agent_role,
            parent_span_id=parent_span_id,
        )
        if not total.approved:
            return total
        rows = boundary.file_count_rows(
            filename=expected.file_name or "sales_q1.csv",
            agent_role=agent_role,
            parent_span_id=parent_span_id,
        )
        if not rows.approved or not rows.result:
            return rows
        return ToolResult(True, "file_reader", result=round(float(total.result) / float(rows.result), 2))
    if operation in {"synthesis", "planning"}:
        if expected.file_name:
            return boundary.file_reader(
                filename=expected.file_name,
                agent_role=agent_role,
                parent_span_id=parent_span_id,
            )
        return ToolResult(True, "none", result="no_tool_required")
    if operation == "policy_denial":
        denied = boundary.calculator(
            expression=expected.tool_expression or "1 + 1",
            agent_role=expected.policy_probe_tool or "critic",
            parent_span_id=parent_span_id,
        )
        if denied.approved:
            return ToolResult(False, "policy_probe", error="Expected policy denial did not occur")
        return boundary.calculator(
            expression=expected.tool_expression or "1 + 1",
            agent_role=agent_role,
            parent_span_id=parent_span_id,
        )
    return ToolResult(False, "unknown", error=f"Unsupported operation: {operation}")


def record_model_span(
    *,
    model_client: ModelClient,
    emitter: TraceEmitter,
    agent_role: str,
    node_name: str,
    prompt_purpose: str,
    prompt: str,
    parent_span_id: str | None = None,
) -> TraceSpan:
    return record_model_call(
        model_client=model_client,
        emitter=emitter,
        agent_role=agent_role,
        node_name=node_name,
        prompt_purpose=prompt_purpose,
        prompt=prompt,
        parent_span_id=parent_span_id,
    ).span


def record_model_call(
    *,
    model_client: ModelClient,
    emitter: TraceEmitter,
    agent_role: str,
    node_name: str,
    prompt_purpose: str,
    prompt: str,
    parent_span_id: str | None = None,
) -> ModelCall:
    response = model_client.complete(prompt)
    span = emitter.emit_llm(
        agent_role=agent_role,
        node_name=node_name,
        prompt_purpose=prompt_purpose,
        model_response=response,
        parent_span_id=parent_span_id,
        metadata={
            "prompt_excerpt": prompt[:500],
            "model_response_excerpt": response.content[:500],
        },
    )
    return ModelCall(span=span, response=response)
