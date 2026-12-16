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
