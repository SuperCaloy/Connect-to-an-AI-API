# Design notes

## Request flow

`src/main.py` exposes `create_app()`. `src/app.py` wires settings, an optional injected LLM client, a log sink, the triage router, and exception handlers that turn errors into clean JSON bodies.

`POST /triage` in `src/routes/triage.py` validates the request body with `TriageRequest`, then calls `TriageService.run(text)`.

## LLM pipeline

1. `src/llm/service.py` checks the kill switch and stub mode first.
2. `src/llm/prompt.py` loads `prompts/triage-v1.md` and builds a two-message conversation (system prompt plus JSON-encoded user text).
3. `src/llm/client.py` wraps the OpenAI-compatible SDK client, owns timeout, retries, backoff, `Retry-After` handling, and maps provider failures to domain errors.
4. `src/llm/parse.py` extracts the JSON object from plain or fenced model text and validates it with `TriageOutput`.
5. On parse or schema failure the service sends one repair message with the exact error. On a second failure it appends a quarantine record to `logs/quarantine.jsonl` and raises `TriageValidationError`.
6. `src/llm/cost_log.py` emits one compact JSON line per request to stdout.

## Configuration

`src/llm/config.py` defines a frozen `Settings` dataclass and reads the five environment variables plus optional `LLM_TIMEOUT_SECONDS`. `.env` is never read into source control.

## Evaluation

`evals/run_evals.py` loads `evals/cases.json`, posts each case through the real app with a real client, and scores the `category` field. Stub mode is refused so a score is always a real model result.
