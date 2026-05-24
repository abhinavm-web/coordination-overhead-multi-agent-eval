from __future__ import annotations

from typing import Any

from jsonschema import Draft202012Validator


def validate_output_schema(output: dict[str, Any], schema: dict[str, Any]) -> tuple[float, list[str]]:
    validator = Draft202012Validator(schema)
    errors = sorted(validator.iter_errors(output), key=lambda err: list(err.path))
    if not errors:
        return 1.0, []
    messages = [err.message for err in errors]
    return 0.0, messages


def completeness_score(output: dict[str, Any], schema: dict[str, Any]) -> tuple[float, list[str]]:
    required = schema.get("required", [])
    if not required:
        return 1.0, []
    present = [field for field in required if field in output and output[field] is not None]
    missing = [field for field in required if field not in present]
    return len(present) / len(required), missing

