from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path
from typing import Mapping

from dotenv import load_dotenv

_TRUE_VALUES = {"1", "true", "yes", "on"}


def _parse_bool(raw: str | None, *, default: bool) -> bool:
    if raw is None:
        return default
    return raw.strip().lower() in _TRUE_VALUES


@dataclass(frozen=True)
class Settings:
    llm_base_url: str = "https://openrouter.ai/api/v1"
    llm_api_key: str = ""
    llm_model: str = "openrouter/free"
    llm_stub: bool = False
    llm_enabled: bool = True
    timeout_seconds: float = 30.0
    max_retries: int = 3
    prompt_path: Path = Path("prompts/triage-v1.md")
    quarantine_path: Path = Path("logs/quarantine.jsonl")

    @classmethod
    def from_env(cls, env: Mapping[str, str]) -> "Settings":
        timeout_raw = env.get("LLM_TIMEOUT_SECONDS")
        timeout_seconds = float(timeout_raw) if timeout_raw not in (None, "") else 30.0
        return cls(
            llm_base_url=env.get("LLM_BASE_URL", "https://openrouter.ai/api/v1"),
            llm_api_key=env.get("LLM_API_KEY", ""),
            llm_model=env.get("LLM_MODEL", "openrouter/free"),
            llm_stub=_parse_bool(env.get("LLM_STUB"), default=False),
            llm_enabled=_parse_bool(env.get("LLM_ENABLED"), default=True),
            timeout_seconds=timeout_seconds,
            prompt_path=Path("prompts/triage-v1.md"),
            quarantine_path=Path("logs/quarantine.jsonl"),
        )


def load_settings() -> Settings:
    load_dotenv()
    return Settings.from_env(os.environ)
