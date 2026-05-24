from __future__ import annotations

import csv
from pathlib import Path

from src.runner import run_condition


def execute_run_plan(
    *,
    run_plan_path: Path,
    tasks_dir: Path,
    expected_dir: Path,
    output_dir: Path,
    model_provider: str,
    limit: int | None = None,
) -> list[dict]:
    results: list[dict] = []
    with run_plan_path.open(encoding="utf-8", newline="") as handle:
        rows = list(csv.DictReader(handle))
    selected = rows[:limit] if limit else rows
    for row in selected:
        result = run_condition(
            task_id=row["task_id"],
            condition=row["architecture_condition"],
            tasks_dir=tasks_dir,
            expected_dir=expected_dir,
            output_dir=output_dir,
            model_provider=model_provider,
        )
        result["run_index"] = int(row["run_index"])
        result["replicate"] = int(row["replicate"])
        results.append(result)
    return results

