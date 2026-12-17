from __future__ import annotations

from typing import Any, Callable

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from src.llm.client import LLMClient
from src.llm.config import Settings, load_settings
from src.llm.cost_log import emit_log
from src.llm.errors import (
    ApiError,
    LLMAuthError,
    LLMConfigError,
    LLMRequestRejectedError,
    LLMTimeoutError,
    LLMUpstreamError,
    TriageValidationError,
)
from src.routes.triage import router as triage_router


def _validation_error_body(exc: RequestValidationError) -> dict[str, Any]:
    errors = exc.errors()
    err: dict[str, Any] = errors[0] if errors else {"loc": ("body",), "msg": "Invalid request body."}
    field = next(
        (
            str(part)
            for part in err.get("loc", ())
            if isinstance(part, str) and part not in ("body", "query", "path")
        ),
        "body",
    )
    message = str(err.get("msg", "Invalid request."))
    prefix = "Value error, "
    if message.startswith(prefix):
        message = message[len(prefix):]
    return {"error": "invalid_input", "field": field, "message": message}


def create_app(
    settings: Settings | None = None,
    *,
    client: Any = None,
    log_sink: Callable[[dict[str, Any]], None] = emit_log,
) -> FastAPI:
    resolved_settings = settings if settings is not None else load_settings()
    resolved_client = client
    if resolved_client is None and resolved_settings.llm_enabled and not resolved_settings.llm_stub:
        try:
            resolved_client = LLMClient(resolved_settings)
        except LLMConfigError:
            resolved_client = None
    app = FastAPI(title="Support Triage API")
    app.state.settings = resolved_settings
    app.state.llm_client = resolved_client
    app.state.log_sink = log_sink
    app.include_router(triage_router)

    @app.exception_handler(ApiError)
    async def handle_api_error(request: Request, exc: ApiError) -> JSONResponse:
        return JSONResponse(
            status_code=exc.status_code,
            content={"error": exc.code, "message": exc.message},
        )

    @app.exception_handler(RequestValidationError)
    async def handle_validation_error(request: Request, exc: RequestValidationError) -> JSONResponse:
        return JSONResponse(status_code=400, content=_validation_error_body(exc))

    @app.exception_handler(TriageValidationError)
    async def handle_triage_validation_error(request: Request, exc: TriageValidationError) -> JSONResponse:
        return JSONResponse(
            status_code=422,
            content={
                "error": "invalid_model_output",
                "message": "The model could not produce a valid triage result.",
            },
        )

    @app.exception_handler(LLMTimeoutError)
    async def handle_llm_timeout(request: Request, exc: LLMTimeoutError) -> JSONResponse:
        return JSONResponse(
            status_code=504,
            content={"error": "llm_timeout", "message": "The model provider timed out."},
        )

    @app.exception_handler(LLMAuthError)
    async def handle_llm_auth(request: Request, exc: LLMAuthError) -> JSONResponse:
        return JSONResponse(
            status_code=502,
            content={"error": "llm_auth_failed", "message": "The model provider rejected the API key."},
        )

    @app.exception_handler(LLMRequestRejectedError)
    async def handle_llm_request_rejected(request: Request, exc: LLMRequestRejectedError) -> JSONResponse:
        return JSONResponse(
            status_code=502,
            content={"error": "llm_request_rejected", "message": "The model provider rejected the request."},
        )

    @app.exception_handler(LLMUpstreamError)
    async def handle_llm_upstream(request: Request, exc: LLMUpstreamError) -> JSONResponse:
        return JSONResponse(
            status_code=502,
            content={"error": "llm_unavailable", "message": "The model provider is temporarily unavailable."},
        )

    @app.exception_handler(Exception)
    async def handle_unexpected_error(request: Request, exc: Exception) -> JSONResponse:
        return JSONResponse(
            status_code=500,
            content={"error": "internal_error", "message": "An unexpected server error occurred."},
        )

    return app
