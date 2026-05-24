from __future__ import annotations

import csv
import random
from pathlib import Path


ARCHITECTURES = [
    "single_agent",
    "orchestrator_worker",
    "graph_workflow",
    "blackboard_workspace",
    "debate_critic",
    "bounded_peer_to_peer",
]


def generate_run_plan(task_ids: list[str], replicates: int, seed: int = 42) -> list[dict[str, int | str]]:
    rows: list[dict[str, int | str]] = []
    for task_id in task_ids:
        for architecture in ARCHITECTURES:
            for replicate in range(1, replicates + 1):
                rows.append(
                    {
                        "task_id": task_id,
                        "architecture_condition": architecture,
                        "replicate": replicate,
                    }
                )
    rng = random.Random(seed)
    rng.shuffle(rows)
    for index, row in enumerate(rows, start=1):
        row["run_index"] = index
    return rows


def write_run_plan(path: Path, rows: list[dict[str, int | str]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=["run_index", "task_id", "architecture_condition", "replicate"])
        writer.writeheader()
        writer.writerows(rows)
