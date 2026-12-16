from __future__ import annotations

import json
import time
from typing import Any, Callable

from pydantic import ValidationError

from src.llm.config import Settings
from src.llm.cost_log import emit_log, iso_now
from src.llm.errors import (
    ApiError,
    LLMAuthError,
    LLMError,
    LLMRequestRejectedError,
    LLMTimeoutError,
    LLMUpstreamError,
    OutputParseError,
    PromptLoadError,
    TriageValidationError,
)
from src.llm.parse import format_schema_error, parse_and_validate
from src.llm.prompt import build_messages, build_repair_messages, load_prompt
from src.llm.schema import FALLBACK_OUTPUT, STUB_OUTPUT, TriageOutput

_LLM_OUTCOMES: tuple[tuple[type[LLMError], str], ...] = (
    (LLMTimeoutError, "timeout"),
    (LLMAuthError, "auth_error"),
    (LLMRequestRejectedError, "request_rejected"),
    (LLMUpstreamError, "upstream_error"),
)


class TriageService:
    def __init__(
        self,
        settings: Settings,
        client: Any,
        *,
        log_sink: Callable[[dict[str, Any]], None] = emit_log,
        clock: Callable[[], float] = time.perf_counter,
    ) -> None:
        self.settings = settings
        self.client = client
        self.log_sink = log_sink
        self.clock = clock

    def _log(self, outcome: str, start: float, **overrides: Any) -> None:
        record: dict[str, Any] = {
            "event": "triage_call",
            "timestamp": iso_now(),
            "prompt_version": self.settings.prompt_path.stem,
            "model": self.settings.llm_model,
            "input_tokens": 0,
            "output_tokens": 0,
            "duration_ms": int((self.clock() - start) * 1000),
            "attempts": 0,
            "repair_count": 0,
            "outcome": outcome,
        }
        record.update(overrides)
        self.log_sink(record)

    def _log_llm_error(
        self,
        start: float,
        exc: LLMError,
        *,
        model: str,
        input_tokens: int,
        output_tokens: int,
        attempts: int,
        repair_count: int,
    ) -> None:
        outcome = "upstream_error"
        for error_type, name in _LLM_OUTCOMES:
            if isinstance(exc, error_type):
                outcome = name
                break
        total_attempts = attempts + int(getattr(exc, "attempts", 0) or 0)
        self._log(
            outcome,
            start,
            model=model,
            input_tokens=input_tokens,
            output_tokens=output_tokens,
            attempts=total_attempts,
            repair_count=repair_count,
        )

    def _quarantine(
        self,
        prompt_version: str,
        text: str,
        error: str,
        raw_outputs: list[str],
    ) -> None:
        path = self.settings.quarantine_path
        path.parent.mkdir(parents=True, exist_ok=True)
        entry = {
            "timestamp": iso_now(),
            "prompt_version": prompt_version,
            "input": text,
            "error": error,
            "raw_outputs": raw_outputs,
        }
        with path.open("a", encoding="utf-8") as handle:
            handle.write(json.dumps(entry, ensure_ascii=False) + "\n")

    def run(self, text: str) -> TriageOutput:
        start = self.clock()
        if not self.settings.llm_enabled:
            self._log("fallback", start)
            return FALLBACK_OUTPUT
        if self.settings.llm_stub:
            self._log("stub", start)
            return STUB_OUTPUT
        try:
            prompt = load_prompt(self.settings.prompt_path)
        except PromptLoadError as exc:
            self._log("prompt_unavailable", start)
            raise ApiError(500, "prompt_unavailable", "The prompt file is missing or empty.") from exc
        if self.client is None:
            self._log("not_configured", start)
            raise ApiError(503, "llm_not_configured", "The model provider is not configured.")

        input_tokens = 0
        output_tokens = 0
        attempts = 0
        model = self.settings.llm_model
        repair_count = 0

        try:
            first = self.client.complete(build_messages(prompt, text))
        except LLMError as exc:
            self._log_llm_error(
                start,
                exc,
                model=model,
                input_tokens=input_tokens,
                output_tokens=output_tokens,
                attempts=attempts,
                repair_count=repair_count,
            )
            raise
        input_tokens += first.input_tokens
        output_tokens += first.output_tokens
        attempts += first.attempts
        model = first.model

        try:
            output = parse_and_validate(first.text)
        except (OutputParseError, ValidationError) as exc:
            repair_count = 1
            repair_messages = build_repair_messages(
                prompt,
                text,
                first.text,
                format_schema_error(exc),
            )
            try:
                second = self.client.complete(repair_messages)
            except LLMError as repair_exc:
                self._log_llm_error(
                    start,
                    repair_exc,
                    model=model,
                    input_tokens=input_tokens,
                    output_tokens=output_tokens,
                    attempts=attempts,
                    repair_count=repair_count,
                )
                raise
            input_tokens += second.input_tokens
            output_tokens += second.output_tokens
            attempts += second.attempts
            model = second.model
            try:
                output = parse_and_validate(second.text)
            except (OutputParseError, ValidationError) as second_exc:
                self._quarantine(
                    prompt.version,
                    text,
                    format_schema_error(second_exc),
                    [first.text, second.text],
                )
                self._log(
                    "quarantined",
                    start,
                    model=model,
                    input_tokens=input_tokens,
                    output_tokens=output_tokens,
                    attempts=attempts,
                    repair_count=repair_count,
                )
                raise TriageValidationError("The model could not produce a valid triage result.") from second_exc
            self._log(
                "repaired",
                start,
                model=model,
                input_tokens=input_tokens,
                output_tokens=output_tokens,
                attempts=attempts,
                repair_count=repair_count,
            )
            return output

        self._log(
            "ok",
            start,
            model=model,
            input_tokens=input_tokens,
            output_tokens=output_tokens,
            attempts=attempts,
            repair_count=repair_count,
        )
        return output
