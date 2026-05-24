from __future__ import annotations

import csv
from pathlib import Path

from src.traces.schema import TraceSpan


ANNOTATION_COLUMNS = [
    "span_id",
    "run_id",
    "task_id",
    "architecture_condition",
    "agent_role",
    "node_name",
    "span_kind",
    "predicted_event_type",
    "event_purpose_rationale",
    "tool_name",
    "parent_span_id",
    "annotator_a_label",
    "annotator_b_label",
    "adjudicated_label",
]


def export_annotation_sample(spans: list[TraceSpan], path: Path, limit: int | None = None) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    sample = spans[:limit] if limit else spans
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=ANNOTATION_COLUMNS)
        writer.writeheader()
        for span in sample:
            writer.writerow(
                {
                    "span_id": span.span_id,
                    "run_id": span.run_id,
                    "task_id": span.task_id,
                    "architecture_condition": span.architecture_condition,
                    "agent_role": span.agent_role,
                    "node_name": span.node_name or "",
                    "span_kind": span.span_kind.value,
                    "predicted_event_type": span.event_type.value,
                    "event_purpose_rationale": span.event_purpose_rationale or "",
                    "tool_name": span.tool_name or "",
                    "parent_span_id": span.parent_span_id or "",
                    "annotator_a_label": "",
                    "annotator_b_label": "",
                    "adjudicated_label": "",
                }
            )

