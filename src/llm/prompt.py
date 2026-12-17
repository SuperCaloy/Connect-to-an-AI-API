from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

from src.llm.errors import PromptLoadError


@dataclass(frozen=True)
class PromptSpec:
    version: str
    system_prompt: str


def load_prompt(path: Path) -> PromptSpec:
    try:
        text = path.read_text(encoding="utf-8")
    except OSError as exc:
        raise PromptLoadError(f"Prompt file could not be read: {path}") from exc
    stripped = text.strip()
    if not stripped:
        raise PromptLoadError(f"Prompt file is empty: {path}")
    return PromptSpec(version=path.stem, system_prompt=stripped)


def build_messages(prompt: PromptSpec, text: str) -> list[dict[str, str]]:
    return [
        {"role": "system", "content": prompt.system_prompt},
        {"role": "user", "content": json.dumps({"text": text}, ensure_ascii=False)},
    ]


def build_repair_messages(
    prompt: PromptSpec,
    text: str,
    broken_output: str,
    error: str,
) -> list[dict[str, str]]:
    messages = build_messages(prompt, text)
    messages.append({"role": "assistant", "content": broken_output})
    messages.append({
        "role": "user",
        "content": (
            f"Your previous answer was rejected for this reason: {error}\n"
            "Return only corrected JSON matching the schema."
        ),
    })
    return messages
