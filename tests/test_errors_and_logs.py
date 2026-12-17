import json
import httpx
import openai
import pytest
from fastapi.testclient import TestClient
from src.app import create_app
from src.llm.client import LLMClient
from src.llm.cost_log import emit_log
from src.llm.errors import LLMAuthError, LLMRequestRejectedError, LLMTimeoutError, LLMUpstreamError
from tests.conftest import FakeLLMClient, completion, make_settings

REQ = httpx.Request("POST", "https://openrouter.ai/api/v1/chat/completions")
LOG_KEYS = {"event", "timestamp", "prompt_version", "model", "input_tokens", "output_tokens", "duration_ms", "attempts", "repair_count", "outcome"}
VALID = '{"category": "bug", "urgency": "high", "suggested_team": "engineering", "confidence": 0.9, "reason": "The export button crashes the app."}'
FALLBACK = {"category": "other", "urgency": "normal", "suggested_team": "general", "confidence": 0.0, "reason": "Automatic triage is temporarily disabled."}

def post_with(prompt_base, fake, **overrides):
    settings = make_settings(prompt_base, llm_stub=False, **overrides)
    logs = []
    http = TestClient(create_app(settings, client=fake, log_sink=logs.append), raise_server_exceptions=False)
    return http, logs

def test_kill_switch_returns_fallback_with_zero_calls_and_log(tmp_path):
    fake = FakeLLMClient([])
    settings = make_settings(tmp_path, llm_enabled=False, llm_api_key="")
    logs = []
    http = TestClient(create_app(settings, client=fake, log_sink=logs.append))
    r = http.post("/triage", json={"text": "hello"})
    assert r.status_code == 200 and r.json() == FALLBACK and fake.calls == []
    assert set(logs[-1]) == LOG_KEYS
    assert (logs[-1]["outcome"], logs[-1]["attempts"], logs[-1]["input_tokens"], logs[-1]["output_tokens"]) == ("fallback", 0, 0, 0)
    assert logs[-1]["prompt_version"] == "triage-v1"

def test_kill_switch_works_even_when_prompt_file_is_missing(tmp_path):
    settings = make_settings(tmp_path, llm_enabled=False, prompt_path=tmp_path / "missing.md")
    http = TestClient(create_app(settings, client=FakeLLMClient([]), log_sink=lambda r: None))
    assert http.post("/triage", json={"text": "hello"}).json() == FALLBACK

def test_success_log_line_has_cost_fields(prompt_base):
    fake = FakeLLMClient([completion(VALID, prompt_tokens=120, completion_tokens=45)])
    http, logs = post_with(prompt_base, fake)
    assert http.post("/triage", json={"text": "Export crashes"}).status_code == 200
    rec = logs[-1]
    assert set(rec) == LOG_KEYS
    assert (rec["event"], rec["prompt_version"], rec["model"], rec["input_tokens"], rec["output_tokens"]) == ("triage_call", "triage-v1", "openrouter/free", 120, 45)
    assert (rec["attempts"], rec["repair_count"], rec["outcome"]) == (1, 0, "ok")
    assert isinstance(rec["duration_ms"], int) and isinstance(rec["timestamp"], str)

@pytest.mark.parametrize("exc,status,code,outcome", [
    (LLMTimeoutError("t"), 504, "llm_timeout", "timeout"),
    (LLMUpstreamError("u"), 502, "llm_unavailable", "upstream_error"),
    (LLMAuthError("a"), 502, "llm_auth_failed", "auth_error"),
    (LLMRequestRejectedError("r"), 502, "llm_request_rejected", "request_rejected"),
])
def test_llm_errors_map_to_clean_json(prompt_base, exc, status, code, outcome):
    http, logs = post_with(prompt_base, FakeLLMClient([exc]))
    r = http.post("/triage", json={"text": "Export crashes"})
    assert r.status_code == status and r.json()["error"] == code
    assert set(r.json()) == {"error", "message"} and logs[-1]["outcome"] == outcome

def test_wrong_key_fails_fast_through_real_client(prompt_base):
    resp = httpx.Response(401, request=REQ, json={"error": {"message": "invalid key"}})
    err = openai.AuthenticationError("bad key", response=resp, body=None)
    class Raw:
        def __init__(self):
            self.calls = 0
            self.chat = type("Chat", (), {"completions": self})()
        def create(self, **kwargs):
            self.calls += 1
            raise err
    settings = make_settings(prompt_base, llm_stub=False, llm_api_key="wrong-key")
    raw = Raw()
    client = LLMClient(settings, raw_client=raw, sleep=lambda s: (_ for _ in ()).throw(AssertionError("must not sleep")))
    logs = []
    http = TestClient(create_app(settings, client=client, log_sink=logs.append))
    r = http.post("/triage", json={"text": "hello"})
    assert r.status_code == 502 and r.json() == {"error": "llm_auth_failed", "message": "The model provider rejected the API key."}
    assert raw.calls == 1 and logs[-1]["outcome"] == "auth_error"

def test_error_during_repair_keeps_first_call_cost(prompt_base):
    fake = FakeLLMClient([completion("not json", 100, 30, attempts=1), LLMTimeoutError("t")])
    http, logs = post_with(prompt_base, fake)
    r = http.post("/triage", json={"text": "hello"})
    assert r.status_code == 504
    rec = logs[-1]
    assert (rec["outcome"], rec["repair_count"], rec["input_tokens"], rec["output_tokens"], rec["attempts"]) == ("timeout", 1, 100, 30, 1)

def test_missing_key_returns_503_not_configured(prompt_base):
    settings = make_settings(prompt_base, llm_stub=False, llm_api_key="")
    logs = []
    http = TestClient(create_app(settings, log_sink=logs.append))
    r = http.post("/triage", json={"text": "hello"})
    assert r.status_code == 503 and r.json() == {"error": "llm_not_configured", "message": "The model provider is not configured."}
    assert logs[-1]["outcome"] == "not_configured"

def test_missing_prompt_returns_500_prompt_unavailable(tmp_path):
    settings = make_settings(tmp_path, llm_stub=False, prompt_path=tmp_path / "missing.md")
    logs = []
    http = TestClient(create_app(settings, client=FakeLLMClient([]), log_sink=logs.append))
    r = http.post("/triage", json={"text": "hello"})
    assert r.status_code == 500 and r.json() == {"error": "prompt_unavailable", "message": "The prompt file is missing or empty."}
    assert logs[-1]["outcome"] == "prompt_unavailable"

def test_emit_log_prints_one_compact_json_line(capsys):
    emit_log({"a": 1})
    assert capsys.readouterr().out.strip() == '{"a":1}'
