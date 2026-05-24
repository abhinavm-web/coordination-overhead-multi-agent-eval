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


CONDITION = "graph_workflow"


def run(manifest: TaskManifest, expected: ExpectedOutput, emitter: TraceEmitter, model_client: ModelClient) -> RunResult:
    if not ensure_supported_task(manifest, expected, emitter):
        return RunResult(emitter.run_id, manifest.task_id, CONDITION, None, "Unsupported task", "UnsupportedTask")

    planner = record_model_span(
        model_client=model_client,
        emitter=emitter,
        agent_role="planner",
        node_name="planner",
        prompt_purpose="Create fixed execution plan before work begins.",
        prompt=(
            "Create a fixed execution plan for the task. Do not execute it. "
            f"Task: {manifest.task_objective}"
        ),
    )
    executor = record_model_span(
        model_client=model_client,
        emitter=emitter,
        agent_role="executor",
        node_name="executor",
        prompt_purpose="Execute planned calculator step.",
        parent_span_id=planner.span_id,
        prompt=(
            f"Execute the planned deterministic operation for task {manifest.task_id} using permitted tools."
        ),
    )
    tool = execute_expected_operation(
        manifest=manifest,
        expected=expected,
        boundary=PolicyBoundary(emitter),
        agent_role="executor",
        parent_span_id=executor.span_id,
    )
    if not tool.approved or tool.result is None:
        return RunResult(emitter.run_id, manifest.task_id, CONDITION, None, tool.error, "PolicyDenied")

    validator = record_model_call(
        model_client=model_client,
        emitter=emitter,
        agent_role="validator",
        node_name="validator",
        prompt_purpose="Validate schema, numeric correctness, and final answer readiness.",
        parent_span_id=executor.span_id,
        prompt=final_answer_prompt(
            manifest=manifest,
            expected=expected,
            tool_result=tool.result,
            architecture_context="Graph workflow executor produced tool evidence; validator finalizes JSON.",
        ),
    )
    output = build_output_from_model_response(response=validator.response, tool_result=tool.result, expected=expected)
    validator.span.metadata["validated_fields"] = sorted(output)
    return RunResult(emitter.run_id, manifest.task_id, CONDITION, output, None, None)
