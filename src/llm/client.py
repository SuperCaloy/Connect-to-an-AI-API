from __future__ import annotations

import random
import time
from dataclasses import dataclass
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from typing import Any, Callable

import openai
from openai import OpenAI

from src.llm.config import Settings
from src.llm.errors import (
    LLMAuthError,
    LLMConfigError,
    LLMError,
    LLMRequestRejectedError,
    LLMTimeoutError,
    LLMUpstreamError,
)


@dataclass(frozen=True)
class Completion:
    text: str
    model: str
    input_tokens: int
    output_tokens: int
    duration_ms: int
    attempts: int


def backoff_delay(retry_index: int, rng: Callable[[], float]) -> float:
    return float((2 ** retry_index) + rng() * 0.25)


def parse_retry_after(value: str | None, now: datetime) -> float | None:
    if value is None:
        return None
    raw = value.strip()
    if not raw:
        return None
    try:
        return max(0.0, float(raw))
    except ValueError:
        pass
    try:
        parsed = parsedate_to_datetime(raw)
    except (TypeError, ValueError, IndexError, OverflowError):
        return None
    if parsed is None:
        return None
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    if now.tzinfo is None:
        now = now.replace(tzinfo=timezone.utc)
    return max(0.0, (parsed - now).total_seconds())


def _with_attempts(error: LLMError, attempts: int) -> LLMError:
    error.attempts = attempts
    return error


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

    def _retry_after_delay(self, exc: openai.APIStatusError) -> float | None:
        response = getattr(exc, "response", None)
        headers = getattr(response, "headers", None)
        if headers is None:
            return None
        return parse_retry_after(headers.get("retry-after"), self._wall_clock())

    def complete(self, messages: list[dict[str, str]]) -> Completion:
        started = self._clock()
        attempts = 0
        while True:
            attempts += 1
            try:
                response = self._raw.chat.completions.create(
                    model=self.settings.llm_model,
                    messages=messages,
                    temperature=0.0,
                )
                choices = getattr(response, "choices", None) or []
                if not choices:
                    raise LLMUpstreamError("The model provider returned no choices.")
                message = getattr(choices[0], "message", None)
                text = getattr(message, "content", None) or ""
                usage = getattr(response, "usage", None)
                input_tokens = int((getattr(usage, "prompt_tokens", 0) or 0)) if usage is not None else 0
                output_tokens = int((getattr(usage, "completion_tokens", 0) or 0)) if usage is not None else 0
                model = getattr(response, "model", None) or self.settings.llm_model
                duration_ms = int((self._clock() - started) * 1000)
                return Completion(
                    text=text,
                    model=model,
                    input_tokens=input_tokens,
                    output_tokens=output_tokens,
                    duration_ms=duration_ms,
                    attempts=attempts,
                )
            except LLMError as exc:
                if not hasattr(exc, "attempts"):
                    exc.attempts = attempts
                raise
            except openai.APITimeoutError as exc:
                if attempts <= self.settings.max_retries:
                    self._sleep(backoff_delay(attempts - 1, self._rng))
                    continue
                raise _with_attempts(
                    LLMTimeoutError("The model provider timed out."), attempts
                ) from exc
            except openai.RateLimitError as exc:
                if attempts <= self.settings.max_retries:
                    delay = self._retry_after_delay(exc)
                    if delay is None:
                        delay = backoff_delay(attempts - 1, self._rng)
                    self._sleep(delay)
                    continue
                raise _with_attempts(
                    LLMUpstreamError("The model provider is temporarily unavailable."), attempts
                ) from exc
            except openai.APIStatusError as exc:
                status = exc.status_code
                if status in (401, 403):
                    raise _with_attempts(
                        LLMAuthError("The model provider rejected the API key."), attempts
                    ) from exc
                if status == 429 or status >= 500:
                    if attempts <= self.settings.max_retries:
                        delay = self._retry_after_delay(exc) if status == 429 else None
                        if delay is None:
                            delay = backoff_delay(attempts - 1, self._rng)
                        self._sleep(delay)
                        continue
                    raise _with_attempts(
                        LLMUpstreamError("The model provider is temporarily unavailable."), attempts
                    ) from exc
                raise _with_attempts(
                    LLMRequestRejectedError("The model provider rejected the request."), attempts
                ) from exc
            except Exception as exc:
                raise _with_attempts(
                    LLMUpstreamError("The model provider is temporarily unavailable."), attempts
                ) from exc
