# Project Rules Index
## Project Commands
- install: py -3 -m pip install -r requirements.txt | dev: py -3 -m uvicorn src.main:app --port 8000 | test: py -3 -m pytest -q | lint: none configured | build: none (interpreted Python)
## Known Pitfalls
- Never read, print, or commit `.env`; only `.env.example` belongs in the repo.
- Never retry provider 400, 401, or 403 responses; retry only timeout, 429, and 5xx.
- Never return raw model output in an HTTP response; quarantine it instead.
## Routing Table
| Rule File | Load When |
| :--- | :--- |
| rules/backend-python.md | Editing Python source, tests, prompts, or eval scripts |
