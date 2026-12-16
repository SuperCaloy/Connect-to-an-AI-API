from datetime import datetime, timezone
from types import SimpleNamespace
import httpx
import openai
import pytest
from src.llm.client import LLMClient, backoff_delay, parse_retry_after
from src.llm.config import Settings
from src.llm.errors import LLMAuthError, LLMRequestRejectedError, LLMTimeoutError, LLMUpstreamError
from tests.conftest import completion

REQ = httpx.Request("POST", "https://openrouter.ai/api/v1/chat/completions")
OK = SimpleNamespace(choices=[SimpleNamespace(message=SimpleNamespace(content="ok"))],
                     usage=SimpleNamespace(prompt_tokens=10, completion_tokens=5), model="openrouter/free")

def status_error(cls, status, headers=None):
    resp = httpx.Response(status, request=REQ, headers=headers or {}, json={"error": {"message": "test"}})
    return cls("test error", response=resp, body={"error": {"message": "test"}})

def timeout_error():
    return openai.APITimeoutError(request=REQ)

class ScriptedRaw:
    def __init__(self, script):
        self.script, self.calls = list(script), 0
        self.chat = SimpleNamespace(completions=self)
    def create(self, **kwargs):
        self.calls += 1
        item = self.script.pop(0)
        if isinstance(item, Exception):
            raise item
        return item

def make(script, rng=lambda: 0.0):
    raw = ScriptedRaw(script)
    sleeps = []
    client = LLMClient(Settings.from_env({"LLM_API_KEY": "test-key"}), raw_client=raw,
                       sleep=sleeps.append, rng=rng, clock=lambda: 0.0)
    return client, raw, sleeps

def test_timeout_twice_then_success_uses_exponential_backoff():
    client, raw, sleeps = make([timeout_error(), timeout_error(), OK])
    result = client.complete([])
    assert (result.text, result.attempts, raw.calls) == ("ok", 3, 3)
    assert sleeps == [1.0, 2.0]

def test_timeout_always_raises_after_three_retries():
    client, raw, sleeps = make([timeout_error()] * 4)
    with pytest.raises(LLMTimeoutError):
        client.complete([])
    assert raw.calls == 4 and sleeps == [1.0, 2.0, 4.0]

def test_jitter_adds_small_random_amount():
    assert backoff_delay(0, lambda: 0.5) == 1.125
    assert 4.0 <= backoff_delay(2, lambda: 0.99) < 4.25
    client, raw, sleeps = make([timeout_error(), OK], rng=lambda: 0.5)
    client.complete([])
    assert sleeps == [1.125]

def test_429_obeys_retry_after_seconds():
    client, raw, sleeps = make([status_error(openai.RateLimitError, 429, {"retry-after": "7"}), OK])
    result = client.complete([])
    assert (result.attempts, sleeps) == (2, [7.0])

def test_429_without_retry_after_uses_backoff_and_500_retries():
    client, raw, sleeps = make([status_error(openai.RateLimitError, 429), OK])
    client.complete([])
    assert sleeps == [1.0]
    client, raw, sleeps = make([status_error(openai.InternalServerError, 500), status_error(openai.InternalServerError, 503), OK])
    result = client.complete([])
    assert (result.attempts, raw.calls, sleeps) == (3, 3, [1.0, 2.0])

@pytest.mark.parametrize("cls,status,expected", [
    (openai.AuthenticationError, 401, LLMAuthError),
    (openai.PermissionDeniedError, 403, LLMAuthError),
    (openai.BadRequestError, 400, LLMRequestRejectedError),
    (openai.NotFoundError, 404, LLMRequestRejectedError),
])
def test_non_retryable_client_errors_fail_fast(cls, status, expected):
    client, raw, sleeps = make([status_error(cls, status), OK])
    with pytest.raises(expected):
        client.complete([])
    assert raw.calls == 1 and sleeps == []

def test_5xx_and_429_always_raise_upstream_after_retries():
    for err in (status_error(openai.InternalServerError, 500), status_error(openai.RateLimitError, 429)):
        client, raw, sleeps = make([err, err, err, err])
        with pytest.raises(LLMUpstreamError):
            client.complete([])
        assert raw.calls == 4 and sleeps == [1.0, 2.0, 4.0]

def test_parse_retry_after_formats():
    now = datetime(2015, 10, 21, 7, 28, 0, tzinfo=timezone.utc)
    assert parse_retry_after("7", now) == 7.0
    assert parse_retry_after("-5", now) == 0.0
    assert parse_retry_after("Wed, 21 Oct 2015 07:28:30 GMT", now) == 30.0
    assert parse_retry_after("soon", now) is None
    assert parse_retry_after(None, now) is None
