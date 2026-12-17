from __future__ import annotations

import json
import re
from typing import Any

from pydantic import ValidationError

from src.llm.errors import OutputParseError
from src.llm.schema import TriageOutput

_FENCE_RE = re.compile(r"```(?:json)?\s*(.*?)```", re.DOTALL)


def extract_json_object(raw: str) -> dict[str, Any]:
    stripped = raw.strip()
    if not stripped:
        raise OutputParseError("Model output was empty.")
    match = _FENCE_RE.search(stripped)
    candidate = match.group(1).strip() if match else stripped
    try:
        parsed = json.loads(candidate)
    except json.JSONDecodeError:
        first = stripped.find("{")
        last = stripped.rfind("}")
        if first != -1 and last > first:
            try:
                parsed = json.loads(stripped[first:last + 1])
            except json.JSONDecodeError as exc:
                raise OutputParseError("Model output was not valid JSON.") from exc
        else:
            raise OutputParseError("Model output was not valid JSON.")
    if not isinstance(parsed, dict):
        raise OutputParseError("Model output must be a JSON object.")
    return parsed


def parse_and_validate(raw: str) -> TriageOutput:
    return TriageOutput.model_validate(extract_json_object(raw))


def format_schema_error(exc: Exception) -> str:
    if isinstance(exc, OutputParseError):
        return str(exc)
    if isinstance(exc, ValidationError):
        return "; ".join(
            f"{'.'.join(str(part) for part in error['loc'])}: {error['msg']}"
            for error in exc.errors()
        )
    return str(exc)
