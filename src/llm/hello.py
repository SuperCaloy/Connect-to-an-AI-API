from __future__ import annotations

import os
from typing import Any

from dotenv import load_dotenv
from openai import OpenAI


def hello(client: Any, model: str) -> str:
    response = client.chat.completions.create(
        model=model,
        messages=[{"role": "user", "content": "Reply with exactly the word: ready"}],
    )
    return (response.choices[0].message.content or "").strip()


def main() -> None:
    load_dotenv()
    client = OpenAI(
        base_url=os.environ.get("LLM_BASE_URL", "https://openrouter.ai/api/v1"),
        api_key=os.environ.get("LLM_API_KEY", ""),
        timeout=30.0,
        max_retries=0,
    )
    model = os.environ.get("LLM_MODEL", "openrouter/free")
    print(hello(client, model))


if __name__ == "__main__":
    main()
