import pytest
from pydantic import ValidationError
from src.llm.schema import TriageOutput, TriageRequest

VALID = {"category": "bug", "urgency": "high", "suggested_team": "engineering", "confidence": 0.9, "reason": "The export button crashes the app."}

def test_valid_output_round_trips():
    assert TriageOutput.model_validate(VALID).model_dump(mode="json") == VALID

@pytest.mark.parametrize("patch", [
    {"category": "refund"}, {"urgency": "urgent"}, {"suggested_team": "sales"},
    {"confidence": 1.5}, {"confidence": -0.1}, {"reason": ""}, {"reason": "x" * 201},
    {"note": "extra"},
])
def test_invalid_output_rejected(patch):
    with pytest.raises(ValidationError):
        TriageOutput.model_validate({**VALID, **patch})

def test_request_rules():
    assert TriageRequest(text="  hello  ").text == "hello"
    assert len(TriageRequest(text="a" * 2000).text) == 2000
    with pytest.raises(ValidationError, match="text must not be blank"):
        TriageRequest(text="   ")
    with pytest.raises(ValidationError, match="text must be at most 2000 characters"):
        TriageRequest(text="a" * 2001)
    for bad in ({}, {"text": 123}):
        with pytest.raises(ValidationError):
            TriageRequest.model_validate(bad)
