import json
from src.llm.prompt import load_prompt
from src.llm.service import TriageService
from tests.conftest import FakeLLMClient, completion, make_settings

VALID_JSON = '{"category": "bug", "urgency": "high", "suggested_team": "engineering", "confidence": 0.9, "reason": "The export button crashes the app."}'

def test_real_path_separates_system_prompt_from_user_text(prompt_base):
    settings = make_settings(prompt_base, llm_stub=False)
    fake = FakeLLMClient([completion(VALID_JSON)])
    logs = []
    out = TriageService(settings, fake, log_sink=logs.append).run("The export button crashes")
    prompt = load_prompt(settings.prompt_path)
    assert out.category.value == "bug" and len(fake.calls) == 1
    assert fake.calls[0] == [
        {"role": "system", "content": prompt.system_prompt},
        {"role": "user", "content": json.dumps({"text": "The export button crashes"}, ensure_ascii=False)},
    ]
    assert logs[-1]["outcome"] == "ok" and logs[-1]["attempts"] == 1
    assert logs[-1]["input_tokens"] == 100 and logs[-1]["output_tokens"] == 30
