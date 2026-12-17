from pathlib import Path
from src.llm.config import Settings

def test_from_env_reads_all_variables():
    s = Settings.from_env({
        "LLM_BASE_URL": "http://localhost:11434/v1/",
        "LLM_API_KEY": "ollama",
        "LLM_MODEL": "gemma3:1b",
        "LLM_STUB": "1",
        "LLM_ENABLED": "false",
        "LLM_TIMEOUT_SECONDS": "12.5",
    })
    assert (s.llm_base_url, s.llm_api_key, s.llm_model) == ("http://localhost:11434/v1/", "ollama", "gemma3:1b")
    assert s.llm_stub is True and s.llm_enabled is False
    assert s.timeout_seconds == 12.5

def test_from_env_defaults():
    s = Settings.from_env({})
    assert s.llm_base_url == "https://openrouter.ai/api/v1"
    assert s.llm_api_key == ""
    assert s.llm_model == "openrouter/free"
    assert s.llm_stub is False and s.llm_enabled is True
    assert s.timeout_seconds == 30.0 and s.max_retries == 3
    assert s.prompt_path == Path("prompts/triage-v1.md")
    assert s.quarantine_path == Path("logs/quarantine.jsonl")

def test_bool_parsing():
    for raw in ["1", "true", "TRUE", "yes", "on"]:
        assert Settings.from_env({"LLM_STUB": raw}).llm_stub is True
    for raw in ["0", "false", "no", "off", ""]:
        assert Settings.from_env({"LLM_ENABLED": raw}).llm_enabled is False
