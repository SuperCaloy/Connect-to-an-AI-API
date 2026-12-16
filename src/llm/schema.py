from __future__ import annotations

from enum import Enum

from pydantic import BaseModel, ConfigDict, Field, field_validator


class Category(str, Enum):
    billing = "billing"
    bug = "bug"
    feature = "feature"
    other = "other"


class Urgency(str, Enum):
    low = "low"
    normal = "normal"
    high = "high"


class Team(str, Enum):
    billing = "billing"
    engineering = "engineering"
    product = "product"
    general = "general"


class TriageRequest(BaseModel):
    text: str

    @field_validator("text")
    @classmethod
    def validate_text(cls, value: str) -> str:
        stripped = value.strip()
        if not stripped:
            raise ValueError("text must not be blank")
        if len(stripped) > 2000:
            raise ValueError("text must be at most 2000 characters")
        return stripped


class TriageOutput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    category: Category
    urgency: Urgency
    suggested_team: Team
    confidence: float = Field(ge=0.0, le=1.0)
    reason: str = Field(min_length=1, max_length=200)


STUB_OUTPUT = TriageOutput(
    category=Category.other,
    urgency=Urgency.normal,
    suggested_team=Team.general,
    confidence=0.0,
    reason="Stub mode returned a fixed placeholder response.",
)

FALLBACK_OUTPUT = TriageOutput(
    category=Category.other,
    urgency=Urgency.normal,
    suggested_team=Team.general,
    confidence=0.0,
    reason="Automatic triage is temporarily disabled.",
)
