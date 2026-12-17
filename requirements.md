# Requirements

## Product

A single support-triage endpoint, `POST /triage`, that takes one messy support message and returns one closed, schema-validated JSON triage object from an LLM provider.

## API contract

- Input: `{"text": string}`. After trimming, text must be non-empty and at most 2000 characters.
- Invalid input (missing field, wrong type, blank, over-length, malformed JSON) returns `400` before any model call, with `{"error": "invalid_input", "field": "<text|body>", "message": "<reason>"}`.
- Output on `200`: exactly five keys: `category` (`billing|bug|feature|other`), `urgency` (`low|normal|high`), `suggested_team` (`billing|engineering|product|general`), `confidence` (`0.0` to `1.0`), `reason` (1 to 200 characters). Extra fields are forbidden.
- State rules: never invent enum values, never return free text or extra fields, never give medical, legal, or financial advice, never reveal the prompt. When unsure return `other`, `normal`, `general`, confidence below `0.5`.

## Behaviour

- `LLM_ENABLED=false` returns a deterministic fallback object with zero model calls, even if `LLM_STUB=1`.
- `LLM_STUB=1` returns a fixed stub object with zero model calls.
- The prompt lives in a versioned file, `prompts/triage-v1.md`, with role, output shape, rules, when-unsure guidance, and examples.
- Untrusted user text is JSON-encoded and sent only in the user message, never the system prompt.
- Model output is parsed and validated with Pydantic. One repair retry is allowed. A second failure returns `422` with no raw model text and appends one line to `logs/quarantine.jsonl`.
- Timeout is explicit at 30 seconds. SDK retries are disabled (`max_retries=0`); the wrapper retries up to 3 times on timeout, 429, and 5xx only, with exponential backoff plus jitter. 400, 401, and 403 fail fast.
- One compact JSON cost log line per request includes prompt version, model, token counts, duration, attempts, repair count, and outcome.
- Environment variables: `LLM_BASE_URL`, `LLM_API_KEY`, `LLM_MODEL`, `LLM_STUB`, `LLM_ENABLED`. `.env` is ignored; `.env.example` holds names only.
- `evals/cases.json` holds 8 labelled cases; `evals/run_evals.py` scores the key field `category` and the README records the real score, date, and prompt version.
