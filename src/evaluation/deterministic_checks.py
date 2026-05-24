from __future__ import annotations

from typing import Any

from src.manifest import ExpectedOutput


def _numeric_match(actual: Any, expected: Any, tolerance: float | None) -> bool:
    try:
        actual_num = float(actual)
        expected_num = float(expected)
    except (TypeError, ValueError):
        return False
    return abs(actual_num - expected_num) <= (tolerance or 0.0)


def answer_correctness(output: dict[str, Any], expected: ExpectedOutput) -> tuple[float, list[str]]:
    if not expected.expected_values:
        return 1.0, []

    correct = 0
    errors: list[str] = []
    for field, expected_value in expected.expected_values.items():
        if field not in output:
            errors.append(f"Missing expected field: {field}")
            continue
        actual = output[field]
        target = expected_value.value
        if expected_value.tolerance is not None:
            ok = _numeric_match(actual, target, expected_value.tolerance)
        else:
            ok = actual == target
        if ok:
            correct += 1
        else:
            errors.append(f"{field}: expected {target!r}, got {actual!r}")

    return correct / len(expected.expected_values), errors

