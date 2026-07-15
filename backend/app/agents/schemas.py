from typing import Literal

from pydantic import BaseModel, Field


# ---------- Agent 1: Profile Analyst ----------

class ProfileAnalystOutput(BaseModel):
    interest_tags: list[str] = Field(min_length=1)
    skill_tags: list[str] = Field(min_length=1)
    work_style_summary: str
    avoid_tags: list[str] = Field(default_factory=list)
    profile_summary: str


# ---------- Agent 2: Career Matcher ----------

class CareerMatch(BaseModel):
    title: str
    reasoning: str
    fit_score: int = Field(ge=0, le=100)


class CareerMatcherOutput(BaseModel):
    matches: list[CareerMatch] = Field(min_length=1, max_length=6)


# ---------- Agent 3: Critic / Verifier ----------

class CriticVerdict(BaseModel):
    title: str
    verdict: Literal["confirmed", "revised", "rejected"]
    note: str
    # populated only when verdict == "revised"
    revised_fit_score: int | None = Field(default=None, ge=0, le=100)


class CriticOutput(BaseModel):
    verdicts: list[CriticVerdict] = Field(min_length=1)
    overall_note: str
