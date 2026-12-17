from fastapi.testclient import TestClient
from src.app import create_app
from tests.conftest import FakeLLMClient, make_settings

STUB = {"category": "other", "urgency": "normal", "suggested_team": "general",
        "confidence": 0.0, "reason": "Stub mode returned a fixed placeholder response."}
FALLBACK = {**STUB, "reason": "Automatic triage is temporarily disabled."}

def make_http(tmp_path, **overrides):
    spy = FakeLLMClient([])
    settings = make_settings(tmp_path, llm_stub=True, llm_api_key="", **overrides)
    return TestClient(create_app(settings, client=spy, log_sink=lambda record: None)), spy

def test_stub_returns_closed_output_without_model_call(tmp_path):
    http, spy = make_http(tmp_path)
    r = http.post("/triage", json={"text": "I was charged twice"})
    assert r.status_code == 200 and r.json() == STUB and spy.calls == []

def test_bad_input_returns_400_naming_field(tmp_path):
    http, spy = make_http(tmp_path)
    cases = [
        ({}, "text", "Field required"),
        ({"text": 123}, "text", None),
        ({"text": ""}, "text", "text must not be blank"),
        ({"text": "   "}, "text", "text must not be blank"),
        ({"text": "a" * 2001}, "text", "text must be at most 2000 characters"),
    ]
    for body, field, message in cases:
        r = http.post("/triage", json=body)
        assert r.status_code == 400
        assert r.json()["error"] == "invalid_input" and r.json()["field"] == field
        if message:
            assert r.json()["message"] == message
    bad_json = http.post("/triage", content="not json", headers={"content-type": "application/json"})
    assert bad_json.status_code == 400 and bad_json.json()["field"] == "body"
    assert spy.calls == []

def test_kill_switch_beats_stub(tmp_path):
    http, spy = make_http(tmp_path, llm_enabled=False)
    r = http.post("/triage", json={"text": "hello"})
    assert r.status_code == 200 and r.json() == FALLBACK and spy.calls == []

def test_two_invalid_replies_return_422_without_raw_model_text(tmp_path):
    from tests.conftest import completion
    (tmp_path / "prompts").mkdir()
    (tmp_path / "prompts" / "triage-v1.md").write_text("PROMPT", encoding="utf-8")
    fake = FakeLLMClient([completion("BANANA one"), completion("BANANA two")])
    settings = make_settings(tmp_path, llm_stub=False)
    http = TestClient(create_app(settings, client=fake, log_sink=lambda record: None))
    r = http.post("/triage", json={"text": "hello"})
    assert r.status_code == 422
    assert r.json() == {"error": "invalid_model_output", "message": "The model could not produce a valid triage result."}
    assert "BANANA" not in r.text
