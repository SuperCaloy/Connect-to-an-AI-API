# Backend Python Rules

## Runtime and commands

- Use `py -3` on this machine for Python commands; `python` may not resolve reliably in PowerShell.
- Run tests from the repository root with `py -3 -m pytest -q`.
- Keep module imports rooted at `src.*` and `evals.*`.

## Layering

- HTTP concerns stay in `src/routes/` and `src/app.py`.
- Orchestration and provider calls stay in `src/llm/`.
- Do not call the provider SDK directly from route handlers.
- Inject `client` and `log_sink` so tests run without network calls.

## Validation and errors

- Validate model output with Pydantic before returning it.
- Map provider errors to the domain classes in `src/llm/errors.py`; never leak raw provider bodies or raw model text.
- Keep input validation before any model call.

## Configuration and secrets

- Read settings through `Settings.from_env`; do not scatter `os.environ` access in business logic.
- Never log API keys or read `.env` in tests or docs.

## Style

- Keep diffs surgical and follow surrounding naming.
- Use type hints and `from __future__ import annotations` in new Python modules.
- Zero em-dashes or en-dashes in repo files.
