from __future__ import annotations

from pathlib import Path
from typing import Any, Iterable

import pytest

from src.llm.client import Completion
from src.llm.config import Settings


def make_settings(base: Path, **overrides: Any) -> Settings:
    defaults: dict[str, Any] = {
        "llm_api_key": "test-key",
        "llm_stub": True,
        "prompt_path": base / "prompts" / "triage-v1.md",
        "quarantine_path": base / "logs" / "quarantine.jsonl",
    }
    defaults.update(overrides)
    return Settings(**defaults)


class FakeLLMClient:
    def __init__(self, responses: Iterable[Any]):
        self.responses = list(responses)
        self.calls: list[list[dict[str, str]]] = []

    def complete(self, messages: list[dict[str, str]]) -> Any:
        self.calls.append(messages)
        item = self.responses.pop(0)
        if isinstance(item, Exception):
            raise item
        return item


def completion(
    text: str = "{}",
    *,
    prompt_tokens: int = 100,
    completion_tokens: int = 30,
    attempts: int = 1,
    model: str = "openrouter/free",
) -> Completion:
    return Completion(
        text=text,
        model=model,
        input_tokens=prompt_tokens,
        output_tokens=completion_tokens,
        duration_ms=0,
        attempts=attempts,
    )


@pytest.fixture
def prompt_base(tmp_path: Path):
    (tmp_path / "prompts").mkdir()
    (tmp_path / "prompts" / "triage-v1.md").write_text("SYSTEM PROMPT FOR TESTS", encoding="utf-8")
    return tmp_path
