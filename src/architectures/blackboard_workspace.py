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


CONDITION = "blackboard_workspace"


def run(manifest: TaskManifest, expected: ExpectedOutput, emitter: TraceEmitter, model_client: ModelClient) -> RunResult:
    if not ensure_supported_task(manifest, expected, emitter):
        return RunResult(emitter.run_id, manifest.task_id, CONDITION, None, "Unsupported task", "UnsupportedTask")

    setup = record_model_span(
        model_client=model_client,
        emitter=emitter,
        agent_role="blackboard_coordinator",
        node_name="blackboard_setup",
        prompt_purpose="Initialize shared workspace, provenance slots, and contribution rules.",
        prompt=f"Prepare a shared workspace for this task: {manifest.task_objective}",
    )
    analyst = record_model_span(
        model_client=model_client,
        emitter=emitter,
        agent_role="workspace_analyst",
        node_name="blackboard_contribute",
        prompt_purpose="Contribute calculation strategy and required evidence to shared workspace.",
        parent_span_id=setup.span_id,
        prompt=f"Contribute the deterministic tool strategy for task {manifest.task_id}",
    )
    tool = execute_expected_operation(
        manifest=manifest,
        expected=expected,
        boundary=PolicyBoundary(emitter),
        agent_role="workspace_analyst",
        parent_span_id=analyst.span_id,
    )
    if not tool.approved or tool.result is None:
        return RunResult(emitter.run_id, manifest.task_id, CONDITION, None, tool.error, "PolicyDenied")

    synth = record_model_call(
        model_client=model_client,
        emitter=emitter,
        agent_role="workspace_synthesizer",
        node_name="blackboard_synthesize",
        prompt_purpose="Read shared workspace contributions and synthesize final answer with provenance.",
        parent_span_id=analyst.span_id,
        prompt=final_answer_prompt(
            manifest=manifest,
            expected=expected,
            tool_result=tool.result,
            architecture_context="Shared workspace contains strategy, provenance, and deterministic tool evidence.",
        ),
    )
    output = build_output_from_model_response(response=synth.response, tool_result=tool.result, expected=expected)
    synth.span.metadata["workspace_items"] = ["calculation_strategy", "calculator_result", "final_answer"]
    return RunResult(emitter.run_id, manifest.task_id, CONDITION, output, None, None)
