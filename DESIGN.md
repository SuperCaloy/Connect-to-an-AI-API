# Design decisions

## 2026-12-16: Initial project setup

- Fresh minimal FastAPI app in this folder, chosen by the user on 2026-12-16, rather than extending a larger boilerplate.
- Provider is OpenRouter (`https://openrouter.ai/api/v1`, model `openrouter/free`), called through the OpenAI-compatible `openai` SDK so swapping to a local model only changes `LLM_BASE_URL`, `LLM_API_KEY`, and `LLM_MODEL`.
- Business logic lives in a pure-Python `src/llm/` package; HTTP routing in `src/routes/triage.py` only wires HTTP to `TriageService`. This keeps the pipeline unit-testable without a network or server.
- `openai` was installed with `py -3 -m pip install openai` after user approval on 2026-12-16.
- `.gitignore` decision: `notes/` is ignored (local Obsidian vault kept out of the public repository). If the user later wants the vault tracked, remove `notes/` from `.gitignore` and record the reversal here.
- `logs/` is ignored because quarantine entries can contain raw model output and user input.
- No denormalization or database: state is intentionally stateless except for append-only log files.
- OpenAPI/Pydantic schema is the single source of truth for the output shape; no hand-written response validation.

## 2026-12-16: Stage 4 and Stage 5 implementation notes

- Retry ownership stays in `LLMClient`, not the SDK: `OpenAI(..., timeout=30.0, max_retries=0)` plus wrapper retries up to 3 on timeout, 429, and 5xx only. Backoff is `2**retry_index + rng()*0.25`; a parseable `Retry-After` overrides the delay for 429. Auth and other 4xx errors fail fast.
- `tests/__init__.py` exists because a `tests` package in site-packages shadowed the repository tests namespace. This is a local test-discovery fix, not production behavior.
- Eval runner refuses stub mode by design, so README scores can only come from real model calls. The 8 cases score only `category`; urgency and team remain recorded labels for future checks.
- Live evidence is pending on 2026-12-16 because `.env` is absent and `LLM_API_KEY` is unset. README marks eval score and live cost arithmetic as pending; observed fallback and auth-error log lines are shown as real non-model-call examples only.
- Public repository publication is pending explicit confirmation and tooling; no remote has been added.

## 2026-12-17: Live evidence recorded

- The pending live evidence was resolved after the user added `.env`: `py -3 -m src.llm.hello` returned `ready`.
- Live eval on 2026-12-17 scored 8/8 (100.0%) on key field `category` with prompt version `triage-v1`.
- Three live triage inputs returned valid five-field objects: a duplicate billing charge, a Safari export crash, and a prompt-injection attempt. The injection attempt was classified `other`, `normal`, `general`, confidence 0.4.
- `openrouter/free` is a router, not a single model. Live calls were served by different free models (`liquid/lfm-3-1.7b:free`, `nvidia/nemotron-3.5-super-vl:free`, `recursive/flint-v1.1:free`, `z-ai/glm-5.3:free`, and others), so the cost log records the actual model per call while configuration stays `openrouter/free`.
- Live kill-switch check with `.env` present returned the fallback with zero attempts. Wrong-key process env override returned 502 `llm_auth_failed` with one attempt and no retries, confirming env precedence over `.env`.
- README now contains the real live response, eval score, cost log line, and 10,000 requests/day token arithmetic. Public repository publication was completed later on 2026-12-17; see below.

## 2026-12-17: Public repository and main branch

- Public repository: `https://github.com/SuperCaloy/Connect-to-an-AI-API`. The remote already had an initial README-only commit `67c0907` on `main`; the Stage 0 to 5 history was merged onto `main` as `bd4bd6f` and pushed.
- GitHub API confirmed `main` is the default branch at `bd4bd6fd91553cc4807c4142bdaa980dc260f8b2`. Local `main` tracks `origin/main`.
- Stale local and remote `master` branches still point at `fdaba47`; deletion is pending explicit confirmation.
