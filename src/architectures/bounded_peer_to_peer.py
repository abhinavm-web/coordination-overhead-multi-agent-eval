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


CONDITION = "bounded_peer_to_peer"


def run(manifest: TaskManifest, expected: ExpectedOutput, emitter: TraceEmitter, model_client: ModelClient) -> RunResult:
    if not ensure_supported_task(manifest, expected, emitter):
        return RunResult(emitter.run_id, manifest.task_id, CONDITION, None, "Unsupported task", "UnsupportedTask")

    peer_a = record_model_span(
        model_client=model_client,
        emitter=emitter,
        agent_role="peer_a",
        node_name="peer_propose",
        prompt_purpose="Peer A proposes a bounded solution step and message to Peer B.",
        prompt=f"Propose the calculation step for this task: {manifest.task_objective}",
    )
    peer_b = record_model_span(
        model_client=model_client,
        emitter=emitter,
        agent_role="peer_b",
        node_name="peer_review",
        prompt_purpose="Peer B reviews Peer A proposal and confirms bounded termination criteria.",
        parent_span_id=peer_a.span_id,
        prompt=f"Review Peer A proposal and confirm deterministic tool plan for task {manifest.task_id}.",
    )
    tool = execute_expected_operation(
        manifest=manifest,
        expected=expected,
        boundary=PolicyBoundary(emitter),
        agent_role="peer_a",
        parent_span_id=peer_b.span_id,
    )
    if not tool.approved or tool.result is None:
        return RunResult(emitter.run_id, manifest.task_id, CONDITION, None, tool.error, "PolicyDenied")

    peer_c = record_model_call(
        model_client=model_client,
        emitter=emitter,
        agent_role="peer_c",
        node_name="peer_finalize",
        prompt_purpose="Peer C finalizes answer after bounded peer exchange.",
        parent_span_id=peer_b.span_id,
        prompt=final_answer_prompt(
            manifest=manifest,
            expected=expected,
            tool_result=tool.result,
            architecture_context="Peer C finalizes after bounded peer proposal and review.",
        ),
    )
    output = build_output_from_model_response(response=peer_c.response, tool_result=tool.result, expected=expected)
    peer_c.span.metadata["max_peer_turns_respected"] = True
    return RunResult(emitter.run_id, manifest.task_id, CONDITION, output, None, None)
