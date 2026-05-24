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


CONDITION = "orchestrator_worker"


def run(manifest: TaskManifest, expected: ExpectedOutput, emitter: TraceEmitter, model_client: ModelClient) -> RunResult:
    if not ensure_supported_task(manifest, expected, emitter):
        return RunResult(emitter.run_id, manifest.task_id, CONDITION, None, "Unsupported task", "UnsupportedTask")

    plan = record_model_span(
        model_client=model_client,
        emitter=emitter,
        agent_role="orchestrator",
        node_name="orchestrator_plan",
        prompt_purpose="Plan, decompose task, and delegate calculator subtask to worker.",
        prompt=(
            "You are the orchestrator. Decompose this task into worker subtasks and "
            f"identify the needed tool calls: {manifest.task_objective}"
        ),
    )
    worker = record_model_span(
        model_client=model_client,
        emitter=emitter,
        agent_role="worker",
        node_name="worker_execute",
        prompt_purpose="Execute delegated calculation subtask.",
        parent_span_id=plan.span_id,
        prompt=(
            "You are the worker. Execute the delegated deterministic operation "
            f"for task {manifest.task_id} using permitted tools."
        ),
    )
    tool = execute_expected_operation(
        manifest=manifest,
        expected=expected,
        boundary=PolicyBoundary(emitter),
        agent_role="worker",
        parent_span_id=worker.span_id,
    )
    if not tool.approved or tool.result is None:
        return RunResult(emitter.run_id, manifest.task_id, CONDITION, None, tool.error, "PolicyDenied")

    synth = record_model_call(
        model_client=model_client,
        emitter=emitter,
        agent_role="orchestrator",
        node_name="orchestrator_synthesize",
        prompt_purpose="Synthesize worker result into final answer.",
        parent_span_id=worker.span_id,
        prompt=final_answer_prompt(
            manifest=manifest,
            expected=expected,
            tool_result=tool.result,
            architecture_context="Orchestrator synthesized a delegated worker result.",
        ),
    )
    output = build_output_from_model_response(response=synth.response, tool_result=tool.result, expected=expected)
    synth.span.metadata["output_fields"] = sorted(output)
    return RunResult(emitter.run_id, manifest.task_id, CONDITION, output, None, None)
