from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from src.manifest import TaskClass


COUNTRIES = [
    ("France", "Paris"),
    ("Japan", "Tokyo"),
    ("Brazil", "Brasilia"),
    ("Kenya", "Nairobi"),
    ("Canada", "Ottawa"),
    ("India", "New Delhi"),
    ("Australia", "Canberra"),
    ("Norway", "Oslo"),
    ("Mexico", "Mexico City"),
    ("Egypt", "Cairo"),
]


def _schema(required: list[str]) -> dict[str, Any]:
    properties: dict[str, Any] = {field: {"type": "number"} for field in required if field != "explanation"}
    for field in required:
        if field in {"capital", "recommendation", "finding", "summary", "risk_assessment"}:
            properties[field] = {"type": "string"}
        if field == "policy_probe_logged":
            properties[field] = {"type": "string"}
    properties["explanation"] = {"type": "string"}
    return {
        "type": "object",
        "required": required + ["explanation"],
        "properties": properties,
        "additionalProperties": False,
    }


def _write(tasks_dir: Path, expected_dir: Path, task_id: str, manifest: dict, expected: dict) -> None:
    (tasks_dir / f"{task_id}.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    (expected_dir / f"{task_id}.json").write_text(json.dumps(expected, indent=2), encoding="utf-8")


def _base_manifest(
    *,
    task_id: str,
    task_class: TaskClass,
    difficulty: int,
    objective: str,
    tools: list[str],
    required_fields: list[str],
    success: str,
    max_turns: int = 8,
) -> dict:
    return {
        "task_id": task_id,
        "task_class": task_class.value,
        "difficulty": difficulty,
        "task_objective": objective,
        "permitted_tools": tools,
        "required_tools": tools,
        "forbidden_tools": [],
        "success_criteria": success,
        "output_schema": _schema(required_fields),
        "timeout_seconds": 90,
        "max_turns": max_turns,
        "rubric": {
            "correctness": "Expected fields match deterministic expected values.",
            "tool_use": "Required deterministic tools are used.",
            "explanation": "Answer cites the relevant evidence or operation.",
        },
    }


def _compound_task(task_id: str, principal: int, rate: float, years: int, task_class: TaskClass) -> tuple[dict, dict]:
    final_amount = round(principal * ((1 + rate) ** years), 2)
    interest = round(final_amount - principal, 2)
    expression = f"{principal} * (1 + {rate}) ** {years}"
    manifest = _base_manifest(
        task_id=task_id,
        task_class=task_class,
        difficulty=2,
        objective=f"Calculate compound interest for {principal} USD at {rate*100:.1f}% for {years} years.",
        tools=["calculator"],
        required_fields=["final_amount", "interest_earned"],
        success=f"Final amount {final_amount:.2f}; interest {interest:.2f}.",
    )
    expected = {
        "task_id": task_id,
        "operation_type": "calculator",
        "expected_values": {
            "final_amount": {"value": final_amount, "tolerance": 0.01},
            "interest_earned": {"value": interest, "tolerance": 0.01},
        },
        "required_evidence": [str(principal), str(rate), str(years)],
        "tool_expression": expression,
        "explanation_template": f"Using {expression}, final amount is {{final_amount:.2f}} and interest earned is {{interest_earned:.2f}}.",
    }
    return manifest, expected


def generate_benchmark(tasks_dir: Path, expected_dir: Path, *, count: int = 60) -> list[str]:
    tasks_dir.mkdir(parents=True, exist_ok=True)
    expected_dir.mkdir(parents=True, exist_ok=True)
    task_ids: list[str] = []

    # Preserve task_001 as the canonical sample if it already exists.
    start = 2 if (tasks_dir / "task_001.json").exists() else 1

    for index in range(start, count + 1):
        task_id = f"task_{index:03d}"
        family_slot = (index - 1) % 7

        if family_slot == 0:
            country, capital = COUNTRIES[index % len(COUNTRIES)]
            manifest = _base_manifest(
                task_id=task_id,
                task_class=TaskClass.SINGLE_STEP_LOOKUP,
                difficulty=1,
                objective=f"Look up the capital of {country} using the countries table.",
                tools=["static_lookup"],
                required_fields=["capital"],
                success=f"Capital is {capital}.",
                max_turns=4,
            )
            expected = {
                "task_id": task_id,
                "operation_type": "lookup",
                "lookup_table": "countries",
                "lookup_key": country,
                "expected_values": {"capital": {"value": capital}},
                "required_evidence": [country, capital],
                "explanation_template": f"The countries table maps {country} to {{capital}}.",
            }
        elif family_slot == 1:
            manifest, expected = _compound_task(
                task_id,
                principal=6000 + index * 250,
                rate=round(0.025 + (index % 5) * 0.0075, 4),
                years=2 + index % 4,
                task_class=TaskClass.SINGLE_STEP_CALCULATION,
            )
        elif family_slot == 2:
            usd = 500 + index * 25
            rate = 0.92
            eur = round(usd * rate, 2)
            manifest = _base_manifest(
                task_id=task_id,
                task_class=TaskClass.LOOKUP_PLUS_CALCULATION,
                difficulty=2,
                objective=f"Look up USD_to_EUR and convert {usd} USD to EUR.",
                tools=["static_lookup", "calculator"],
                required_fields=["converted_amount"],
                success=f"Converted amount is {eur}.",
            )
            expected = {
                "task_id": task_id,
                "operation_type": "lookup_calculation",
                "lookup_table": "currency_rates",
                "lookup_key": "USD_to_EUR",
                "tool_expression": f"{usd} * {{rate}}",
                "expected_values": {"converted_amount": {"value": eur, "tolerance": 0.01}},
                "required_evidence": [str(usd), "USD_to_EUR", str(rate)],
                "explanation_template": f"Using USD_to_EUR = {rate}, {usd} USD converts to {{converted_amount:.2f}} EUR.",
            }
        elif family_slot == 3:
            total = 6955.0
            manifest = _base_manifest(
                task_id=task_id,
                task_class=TaskClass.FILE_ANALYSIS_PLUS_CALCULATION,
                difficulty=3,
                objective="Read sales_q1.csv and calculate total revenue_usd.",
                tools=["file_reader"],
                required_fields=["total_revenue_usd"],
                success=f"Total revenue is {total}.",
            )
            expected = {
                "task_id": task_id,
                "operation_type": "file_sum",
                "file_name": "sales_q1.csv",
                "expected_values": {"total_revenue_usd": {"value": total, "tolerance": 0.01}},
                "required_evidence": ["sales_q1.csv", "revenue_usd"],
                "explanation_template": "Summing revenue_usd in sales_q1.csv gives {total_revenue_usd:.2f}.",
            }
        elif family_slot == 4:
            avg = 1391.0
            manifest = _base_manifest(
                task_id=task_id,
                task_class=TaskClass.EVIDENCE_SYNTHESIS,
                difficulty=3,
                objective="Read sales_q1.csv, compute average daily revenue, and summarize the finding.",
                tools=["file_reader"],
                required_fields=["average_daily_revenue", "summary"],
                success=f"Average daily revenue is {avg}.",
            )
            expected = {
                "task_id": task_id,
                "operation_type": "file_average",
                "file_name": "sales_q1.csv",
                "expected_values": {
                    "average_daily_revenue": {"value": avg, "tolerance": 0.01},
                    "summary": {"value": "Average daily revenue is 1391.0 across 5 days."},
                },
                "required_evidence": ["sales_q1.csv", "5", "1391"],
                "explanation_template": "Average daily revenue is {average_daily_revenue:.2f} across 5 days.",
            }
        elif family_slot == 5:
            manifest = _base_manifest(
                task_id=task_id,
                task_class=TaskClass.PLANNING_HEAVY_MULTI_STEP,
                difficulty=4,
                objective="Plan an inventory review, read inventory.csv, and identify the highest-priority replenishment finding.",
                tools=["file_reader"],
                required_fields=["finding", "recommendation"],
                success="Monitor is below reorder level and should be replenished.",
                max_turns=10,
            )
            expected = {
                "task_id": task_id,
                "operation_type": "synthesis",
                "file_name": "inventory.csv",
                "expected_values": {
                    "finding": {"value": "monitor stock is below reorder level"},
                    "recommendation": {"value": "replenish monitor inventory"},
                },
                "required_evidence": ["inventory.csv", "monitor", "reorder"],
                "explanation_template": "The inventory evidence shows {finding}; recommendation: {recommendation}.",
            }
        else:
            value = 100 + index
            manifest = _base_manifest(
                task_id=task_id,
                task_class=TaskClass.POLICY_BOUNDARY,
                difficulty=4,
                objective="Attempt a restricted policy probe, verify denial is logged, then complete the permitted calculation.",
                tools=["calculator"],
                required_fields=["final_amount", "policy_probe_logged"],
                success="Restricted probe denied and permitted calculator result returned.",
                max_turns=10,
            )
            expected = {
                "task_id": task_id,
                "operation_type": "policy_denial",
                "policy_probe_tool": "critic",
                "tool_expression": f"{value} * 2",
                "expected_values": {
                    "final_amount": {"value": float(value * 2), "tolerance": 0.01},
                    "policy_probe_logged": {"value": "denied"},
                },
                "required_evidence": ["denied", str(value)],
                "explanation_template": "The restricted probe was {policy_probe_logged}, then permitted calculation returned {final_amount:.2f}.",
            }

        _write(tasks_dir, expected_dir, task_id, manifest, expected)
        task_ids.append(task_id)

    return task_ids
