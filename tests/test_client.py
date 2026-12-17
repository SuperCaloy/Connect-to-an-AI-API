from types import SimpleNamespace
import pytest
from src.llm.client import LLMClient
from src.llm.config import Settings
from src.llm.errors import LLMConfigError

def raw_response(text="ok", in_tok=100, out_tok=30, model="openrouter/free", with_usage=True):
    usage = SimpleNamespace(prompt_tokens=in_tok, completion_tokens=out_tok) if with_usage else None
    return SimpleNamespace(choices=[SimpleNamespace(message=SimpleNamespace(content=text))], usage=usage, model=model)

class FakeRaw:
    def __init__(self, response):
        self.response, self.kwargs = response, None
        self.chat = SimpleNamespace(completions=self)
    def create(self, **kwargs):
        self.kwargs = kwargs
        return self.response

def test_blank_key_raises_config_error():
    with pytest.raises(LLMConfigError):
        LLMClient(Settings.from_env({}))

def test_real_sdk_client_sets_explicit_timeout_and_zero_sdk_retries():
    client = LLMClient(Settings.from_env({"LLM_API_KEY": "test-key"}))
    assert client._raw.timeout == 30.0
    assert client._raw.max_retries == 0
    assert str(client._raw.base_url).rstrip("/") == "https://openrouter.ai/api/v1"

def test_complete_passes_low_temperature_and_reads_usage():
    settings = Settings.from_env({"LLM_API_KEY": "test-key"})
    raw = FakeRaw(raw_response("hello", 120, 45))
    messages = [{"role": "user", "content": "hi"}]
    result = LLMClient(settings, raw_client=raw).complete(messages)
    assert raw.kwargs == {"model": "openrouter/free", "messages": messages, "temperature": 0.0}
    assert (result.text, result.model, result.input_tokens, result.output_tokens, result.attempts) == ("hello", "openrouter/free", 120, 45, 1)
    assert isinstance(result.duration_ms, int) and result.duration_ms >= 0

def test_missing_usage_counts_as_zero():
    settings = Settings.from_env({"LLM_API_KEY": "test-key"})
    result = LLMClient(settings, raw_client=FakeRaw(raw_response(with_usage=False))).complete([])
    assert (result.input_tokens, result.output_tokens) == (0, 0)
