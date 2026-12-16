from __future__ import annotations

import random
import time
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any, Callable

from openai import OpenAI

from src.llm.config import Settings
from src.llm.errors import LLMConfigError


@dataclass(frozen=True)
class Completion:
    text: str
    model: str
    input_tokens: int
    output_tokens: int
    duration_ms: int
    attempts: int


class LLMClient:
    def __init__(
        self,
        settings: Settings,
        *,
        raw_client: Any = None,
        sleep: Callable[[float], None] = time.sleep,
        rng: Callable[[], float] = random.random,
        clock: Callable[[], float] = time.monotonic,
        wall_clock: Callable[[], datetime] | None = None,
    ) -> None:
        self.settings = settings
        self._sleep = sleep
        self._rng = rng
        self._clock = clock
        self._wall_clock = wall_clock or (lambda: datetime.now(timezone.utc))
        if raw_client is None:
            if not settings.llm_api_key.strip():
                raise LLMConfigError("The model provider is not configured.")
            self._raw = OpenAI(
                base_url=settings.llm_base_url,
                api_key=settings.llm_api_key,
                timeout=settings.timeout_seconds,
                max_retries=0,
            )
        else:
            self._raw = raw_client

    def complete(self, messages: list[dict[str, str]]) -> Completion:
        started = self._clock()
        response = self._raw.chat.completions.create(
            model=self.settings.llm_model,
            messages=messages,
            temperature=0.0,
        )
        text = response.choices[0].message.content or ""
        usage = getattr(response, "usage", None)
        input_tokens = (getattr(usage, "prompt_tokens", 0) or 0) if usage is not None else 0
        output_tokens = (getattr(usage, "completion_tokens", 0) or 0) if usage is not None else 0
        model = getattr(response, "model", None) or self.settings.llm_model
        duration_ms = int((self._clock() - started) * 1000)
        return Completion(
            text=text,
            model=model,
            input_tokens=input_tokens,
            output_tokens=output_tokens,
            duration_ms=duration_ms,
            attempts=1,
        )
