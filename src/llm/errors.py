from __future__ import annotations


class ApiError(Exception):
    def __init__(self, status_code: int, code: str, message: str) -> None:
        super().__init__(message)
        self.status_code = status_code
        self.code = code
        self.message = message


class OutputParseError(Exception):
    pass


class PromptLoadError(Exception):
    pass


class LLMConfigError(Exception):
    pass


class LLMError(Exception):
    pass


class LLMTimeoutError(LLMError):
    pass


class LLMAuthError(LLMError):
    pass


class LLMRequestRejectedError(LLMError):
    pass


class LLMUpstreamError(LLMError):
    pass


class TriageValidationError(Exception):
    pass
