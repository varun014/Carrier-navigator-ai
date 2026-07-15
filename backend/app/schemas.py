from datetime import datetime
from typing import Any, Optional

from pydantic import BaseModel, EmailStr, Field


# ---------- Auth ----------

class SignupRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)


class LoginRequest(BaseModel):
    email: EmailStr
    password: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"


class UserOut(BaseModel):
    id: str
    email: EmailStr

    class Config:
        from_attributes = True


# ---------- Career questionnaire ----------

class QuestionnaireAnswers(BaseModel):
    """The raw form the user fills in. Kept as plain strings/lists on
    purpose -- turning this into a structured profile is literally the
    Profile Analyst agent's job, not the frontend's."""
    interests: str = Field(min_length=1, max_length=2000)
    skills: str = Field(min_length=1, max_length=2000)
    work_style: str = Field(min_length=1, max_length=2000)
    dislikes: Optional[str] = Field(default="", max_length=2000)


class AnalyzeRequest(BaseModel):
    answers: QuestionnaireAnswers
    # Present only on a "push back and re-run" request.
    feedback: Optional[str] = Field(default=None, max_length=1000)
    parent_submission_id: Optional[str] = None


class SubmissionOut(BaseModel):
    id: str
    parent_submission_id: Optional[str] = None
    feedback_text: Optional[str] = None
    raw_answers: dict[str, Any]
    profile_output: Optional[dict[str, Any]] = None
    matcher_output: Optional[dict[str, Any]] = None
    critic_output: Optional[dict[str, Any]] = None
    final_output: Optional[dict[str, Any]] = None
    had_disagreement: bool
    error_message: Optional[str] = None
    created_at: datetime

    class Config:
        from_attributes = True
