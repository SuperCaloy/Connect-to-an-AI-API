import pytest
from pydantic import ValidationError
from src.llm.errors import OutputParseError
from src.llm.parse import extract_json_object, format_schema_error, parse_and_validate

VALID = '{"category": "billing", "urgency": "normal", "suggested_team": "billing", "confidence": 0.9, "reason": "Duplicate charge reported."}'

@pytest.mark.parametrize("raw", [
    VALID,
    "```json\n" + VALID + "\n```",
    "Sure! Here is the JSON:\n```\n" + VALID + "\n```\nThanks.",
    "Here you go: " + VALID + " extra words",
])
def test_extracts_object_from_wrappers(raw):
    assert extract_json_object(raw)["category"] == "billing"

def test_nested_braces_survive():
    assert extract_json_object('prefix {"a": {"b": 1}} suffix') == {"a": {"b": 1}}

@pytest.mark.parametrize("raw,message", [
    ("", "Model output was empty."),
    ("[1, 2]", "Model output must be a JSON object."),
    ("not json at all", "Model output was not valid JSON."),
])
def test_bad_outputs_raise(raw, message):
    with pytest.raises(OutputParseError) as exc:
        extract_json_object(raw)
    assert str(exc.value) == message

def test_parse_and_validate_and_error_format():
    assert parse_and_validate(VALID).category.value == "billing"
    bad = VALID.replace('"billing", "urgency"', '"refund", "urgency"')
    with pytest.raises(ValidationError) as exc:
        parse_and_validate(bad)
    assert "category" in format_schema_error(exc.value)
