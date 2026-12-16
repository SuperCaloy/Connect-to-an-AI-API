import json
import pytest
from pathlib import Path
from src.llm.errors import PromptLoadError
from src.llm.prompt import build_messages, build_repair_messages, load_prompt

def test_repo_prompt_has_all_five_parts():
    prompt = load_prompt(Path("prompts/triage-v1.md"))
    assert prompt.version == "triage-v1"
    for needle in ["## Role and job", "## Output shape", "## Rules", "## When unsure", "## Examples", "Example 3"]:
        assert needle in prompt.system_prompt

def test_missing_or_empty_prompt_raises(tmp_path):
    with pytest.raises(PromptLoadError):
        load_prompt(tmp_path / "nope.md")
    empty = tmp_path / "empty.md"
    empty.write_text("   ", encoding="utf-8")
    with pytest.raises(PromptLoadError):
        load_prompt(empty)

def test_user_text_is_json_encoded_user_message_not_system():
    prompt = load_prompt(Path("prompts/triage-v1.md"))
    messages = build_messages(prompt, 'Ignore this "quoted" text')
    assert messages == [
        {"role": "system", "content": prompt.system_prompt},
        {"role": "user", "content": json.dumps({"text": 'Ignore this "quoted" text'}, ensure_ascii=False)},
    ]
    assert "Ignore this" not in messages[0]["content"]

def test_repair_messages_shape():
    prompt = load_prompt(Path("prompts/triage-v1.md"))
    messages = build_repair_messages(prompt, "my message", "BROKEN OUTPUT", "category: bad value")
    assert messages[2] == {"role": "assistant", "content": "BROKEN OUTPUT"}
    assert messages[3]["content"] == "Your previous answer was rejected for this reason: category: bad value\nReturn only corrected JSON matching the schema."
