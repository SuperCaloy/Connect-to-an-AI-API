import json
import pytest
from src.llm.errors import TriageValidationError
from src.llm.service import TriageService
from tests.conftest import FakeLLMClient, completion, make_settings

VALID = '{"category": "bug", "urgency": "high", "suggested_team": "engineering", "confidence": 0.9, "reason": "The export button crashes the app."}'

def test_fenced_reply_is_accepted_without_repair(prompt_base):
    settings = make_settings(prompt_base, llm_stub=False)
    fake = FakeLLMClient([completion("```json\n" + VALID + "\n```")])
    logs = []
    out = TriageService(settings, fake, log_sink=logs.append).run("Export crashes")
    assert out.category.value == "bug" and len(fake.calls) == 1
    assert logs[-1]["repair_count"] == 0 and logs[-1]["outcome"] == "ok"

def test_invalid_then_valid_triggers_exactly_one_repair(prompt_base):
    settings = make_settings(prompt_base, llm_stub=False)
    bad = '{"category": "refund", "urgency": "high", "suggested_team": "engineering", "confidence": 0.9, "reason": "Bad category."}'
    fake = FakeLLMClient([completion(bad, 100, 30, attempts=1), completion(VALID, 80, 20, attempts=2)])
    logs = []
    out = TriageService(settings, fake, log_sink=logs.append).run("Export crashes")
    assert out.category.value == "bug" and len(fake.calls) == 2
    repair = fake.calls[1]
    assert repair[:2] == fake.calls[0] and len(repair) == 4
    assert repair[2] == {"role": "assistant", "content": bad}
    assert "category" in repair[3]["content"]
    assert "Your previous answer was rejected for this reason" in repair[3]["content"]
    record = logs[-1]
    assert (record["outcome"], record["repair_count"], record["attempts"]) == ("repaired", 1, 3)
    assert (record["input_tokens"], record["output_tokens"]) == (180, 50)

def test_two_invalid_replies_quarantine_and_raise(prompt_base):
    settings = make_settings(prompt_base, llm_stub=False)
    raw1, raw2 = "BANANA one", "BANANA two"
    fake = FakeLLMClient([completion(raw1), completion(raw2)])
    logs = []
    with pytest.raises(TriageValidationError) as exc:
        TriageService(settings, fake, log_sink=logs.append).run("hello")
    assert str(exc.value) == "The model could not produce a valid triage result."
    assert len(fake.calls) == 2
    lines = settings.quarantine_path.read_text(encoding="utf-8").splitlines()
    assert len(lines) == 1
    entry = json.loads(lines[0])
    assert entry["prompt_version"] == "triage-v1" and entry["input"] == "hello"
    assert entry["raw_outputs"] == [raw1, raw2] and entry["error"]
    assert entry["timestamp"]
    record = logs[-1]
    assert (record["outcome"], record["repair_count"]) == ("quarantined", 1)
