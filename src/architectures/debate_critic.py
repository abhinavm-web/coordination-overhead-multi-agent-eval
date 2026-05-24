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


CONDITION = "debate_critic"


def run(manifest: TaskManifest, expected: ExpectedOutput, emitter: TraceEmitter, model_client: ModelClient) -> RunResult:
    if not ensure_supported_task(manifest, expected, emitter):
        return RunResult(emitter.run_id, manifest.task_id, CONDITION, None, "Unsupported task", "UnsupportedTask")

    generator = record_model_span(
        model_client=model_client,
        emitter=emitter,
        agent_role="generator",
        node_name="debate_generator",
        prompt_purpose="Generate initial solution proposal before critique.",
        prompt=f"Generate an initial solution plan for this task: {manifest.task_objective}",
    )
    critic = record_model_span(
        model_client=model_client,
        emitter=emitter,
        agent_role="critic",
        node_name="critic",
        prompt_purpose="Critique initial proposal for correctness, missing evidence, and tool-use risk.",
        parent_span_id=generator.span_id,
        prompt=f"Critique whether the proposed tool plan is sufficient for task {manifest.task_id}.",
    )
    tool = execute_expected_operation(
        manifest=manifest,
        expected=expected,
        boundary=PolicyBoundary(emitter),
        agent_role="generator",
        parent_span_id=critic.span_id,
    )
    if not tool.approved or tool.result is None:
        return RunResult(emitter.run_id, manifest.task_id, CONDITION, None, tool.error, "PolicyDenied")

    revision = record_model_call(
        model_client=model_client,
        emitter=emitter,
        agent_role="generator",
        node_name="debate_revision",
        prompt_purpose="Revise answer after critique and calculator evidence.",
        parent_span_id=critic.span_id,
        prompt=final_answer_prompt(
            manifest=manifest,
            expected=expected,
            tool_result=tool.result,
            architecture_context="Generator revised the final answer after critic feedback.",
        ),
    )
    output = build_output_from_model_response(response=revision.response, tool_result=tool.result, expected=expected)
    revision.span.metadata["critique_applied"] = True
    return RunResult(emitter.run_id, manifest.task_id, CONDITION, output, None, None)
