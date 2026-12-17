# Tech stack

- Python 3.11: application runtime.
- FastAPI: HTTP app and routing.
- Pydantic 2: request and response validation.
- OpenAI Python SDK: OpenAI-compatible client used against OpenRouter.
- OpenRouter: hosted model provider (`openrouter/free`).
- python-dotenv: loads `.env` into process environment.
- uvicorn: local ASGI server.
- httpx: HTTP test helpers and provider error fixtures.
- pytest: unit and route tests.
