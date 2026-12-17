from __future__ import annotations

import json
import sys
from dataclasses import dataclass, replace
from pathlib import Path
from typing import Any, Callable

from fastapi.testclient import TestClient

from src.app import create_app
from src.llm.config import Settings, load_settings
from src.llm.cost_log import emit_log


@dataclass(frozen=True)
class EvalResult:
    matched: int
    total: int
    percentage: float
    failures: list[str]


def load_cases(path: Path = Path("evals/cases.json")) -> list[dict[str, Any]]:
    return json.loads(path.read_text(encoding="utf-8"))


def score_outputs(
    cases: list[dict[str, Any]],
    outputs: dict[str, dict[str, Any] | None],
) -> EvalResult:
    matched = 0
    failures: list[str] = []
    for case in cases:
        output = outputs.get(case["id"])
        if isinstance(output, dict) and output.get("category") == case["expected_category"]:
            matched += 1
        else:
            failures.append(case["id"])
    total = len(cases)
    percentage = round(100 * matched / total, 1) if total else 0.0
    return EvalResult(matched=matched, total=total, percentage=percentage, failures=failures)


def evaluate(
    settings: Settings,
    client: Any = None,
    sink: Callable[[dict[str, Any]], None] = emit_log,
) -> EvalResult:
    if settings.llm_stub:
        raise RuntimeError("Refusing to run evals in stub mode.")
    cases = load_cases()
    eval_settings = replace(settings, llm_enabled=True)
    app = create_app(eval_settings, client=client, log_sink=sink)
    outputs: dict[str, dict[str, Any] | None] = {}
    with TestClient(app, raise_server_exceptions=False) as http:
        for case in cases:
            response = http.post("/triage", json={"text": case["text"]})
            outputs[case["id"]] = response.json() if response.status_code == 200 else None
    return score_outputs(cases, outputs)


def main() -> None:
    settings = load_settings()
    try:
        result = evaluate(settings)
    except RuntimeError as exc:
        print(str(exc), file=sys.stderr)
        raise SystemExit(2) from exc
    for case_id in result.failures:
        print(case_id)
    print(
        f"Score: {result.matched}/{result.total} ({result.percentage}%) "
        "on key field 'category' (prompt triage-v1)"
    )


if __name__ == "__main__":
    main()
