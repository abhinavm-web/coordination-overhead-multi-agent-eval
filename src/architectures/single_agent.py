from __future__ import annotations

from src.architectures.common import (
    RunResult,
    build_output_from_model_response,
    ensure_supported_task,
    execute_expected_operation,
    final_answer_prompt,
    record_model_call,
    record_model_span,
)
from src.llm.client import ModelClient
from src.manifest import ExpectedOutput, TaskManifest
from src.runtime.trace_emitter import TraceEmitter
from src.tools.policy_boundary import PolicyBoundary


CONDITION = "single_agent"


def run(manifest: TaskManifest, expected: ExpectedOutput, emitter: TraceEmitter, model_client: ModelClient) -> RunResult:
    if not ensure_supported_task(manifest, expected, emitter):
        return RunResult(emitter.run_id, manifest.task_id, CONDITION, None, "Unsupported task", "UnsupportedTask")

    reasoning = record_model_span(
        model_client=model_client,
        emitter=emitter,
        agent_role="single_agent",
        node_name="single_agent",
        prompt_purpose="Interpret task, select calculator, and solve directly.",
        prompt=(
            "You are the single-agent baseline. Decide the direct tool-mediated solution "
            f"for this task: {manifest.task_objective}"
        ),
    )
    tool = execute_expected_operation(
        manifest=manifest,
        expected=expected,
        boundary=PolicyBoundary(emitter),
        agent_role="single_agent",
        parent_span_id=reasoning.span_id,
    )
    if not tool.approved or tool.result is None:
        return RunResult(emitter.run_id, manifest.task_id, CONDITION, None, tool.error, "PolicyDenied")

    final = record_model_call(
        model_client=model_client,
        emitter=emitter,
        agent_role="single_agent",
        node_name="single_agent",
        prompt_purpose="Convert calculator result into final schema-valid answer.",
        parent_span_id=reasoning.span_id,
        prompt=final_answer_prompt(
            manifest=manifest,
            expected=expected,
            tool_result=tool.result,
            architecture_context="Single agent directly solved the task using the permitted deterministic tool.",
        ),
    )
    output = build_output_from_model_response(response=final.response, tool_result=tool.result, expected=expected)
    final.span.metadata["output_fields"] = sorted(output)
    return RunResult(emitter.run_id, manifest.task_id, CONDITION, output, None, None)
