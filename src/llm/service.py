from __future__ import annotations

import time
from typing import Any, Callable

from pydantic import ValidationError

from src.llm.config import Settings
from src.llm.cost_log import emit_log, iso_now
from src.llm.errors import ApiError, PromptLoadError, TriageValidationError
from src.llm.prompt import build_messages, load_prompt
from src.llm.schema import FALLBACK_OUTPUT, STUB_OUTPUT, TriageOutput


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
        first = self.client.complete(build_messages(prompt, text))
        try:
            output = TriageOutput.model_validate_json(first.text)
        except ValidationError as exc:
            raise TriageValidationError("The model could not produce a valid triage result.") from exc
        self._log(
            "ok",
            start,
            model=first.model,
            input_tokens=first.input_tokens,
            output_tokens=first.output_tokens,
            attempts=first.attempts,
        )
        return output
