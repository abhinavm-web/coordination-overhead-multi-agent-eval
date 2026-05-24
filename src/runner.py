from __future__ import annotations

import json
import uuid
from dataclasses import asdict
from pathlib import Path

from src.architectures import (
    blackboard_workspace,
    bounded_peer_to_peer,
    debate_critic,
    graph_workflow,
    orchestrator_worker,
    single_agent,
)
from src.architectures.common import RunResult
from src.evaluation.quality_evaluator import evaluate_quality
from src.llm.client import ModelClient, create_model_client
from src.manifest import load_expected_output, load_manifest
from src.runtime.trace_emitter import TraceEmitter


RUNNERS = {
    "single_agent": single_agent.run,
    "orchestrator_worker": orchestrator_worker.run,
    "graph_workflow": graph_workflow.run,
    "blackboard_workspace": blackboard_workspace.run,
    "debate_critic": debate_critic.run,
    "bounded_peer_to_peer": bounded_peer_to_peer.run,
}


def run_condition(
    *,
    task_id: str,
    condition: str,
    tasks_dir: Path,
    expected_dir: Path,
    output_dir: Path,
    model_provider: str = "offline",
    model_client: ModelClient | None = None,
) -> dict:
    manifest = load_manifest(tasks_dir / f"{task_id}.json")
    expected = load_expected_output(expected_dir / f"{task_id}.json")
    run_id = f"{task_id}__{condition}__{uuid.uuid4().hex[:8]}"
    emitter = TraceEmitter(
        run_id=run_id,
        task_id=task_id,
        architecture_condition=condition,
    )
    runner = RUNNERS[condition]
    client = model_client or create_model_client(model_provider)
    result: RunResult = runner(manifest, expected, emitter, client)

    run_dir = output_dir / run_id
    trace_path = run_dir / "traces.jsonl"
    summary_path = run_dir / "run_summary.json"
    quality_path = run_dir / "quality.json"
    emitter.write(trace_path)
    summary = asdict(result)
    summary["model_provider"] = model_provider
    summary_path.parent.mkdir(parents=True, exist_ok=True)
    summary_path.write_text(json.dumps(summary, indent=2), encoding="utf-8")

    if result.output is not None:
        quality = evaluate_quality(
            run_id=run_id,
            architecture_condition=condition,
            manifest=manifest,
            expected=expected,
            output=result.output,
            spans=emitter.spans,
        )
        quality_path.write_text(quality.model_dump_json(indent=2), encoding="utf-8")
    return {
        "run_id": run_id,
        "condition": condition,
        "trace_path": str(trace_path),
        "summary_path": str(summary_path),
        "quality_path": str(quality_path) if result.output is not None else None,
        "model_provider": model_provider,
        "error": result.error,
    }


def run_task_all_conditions(
    *,
    task_id: str,
    tasks_dir: Path,
    expected_dir: Path,
    output_dir: Path,
    model_provider: str = "offline",
) -> list[dict]:
    client = create_model_client(model_provider)
    return [
        run_condition(
            task_id=task_id,
            condition=condition,
            tasks_dir=tasks_dir,
            expected_dir=expected_dir,
            output_dir=output_dir,
            model_provider=model_provider,
            model_client=client,
        )
        for condition in RUNNERS
    ]
