import uuid
from datetime import datetime, timezone

from sqlalchemy import Boolean, Column, DateTime, ForeignKey, JSON, String, Text
from sqlalchemy.orm import relationship

from app.database import Base


def _uuid() -> str:
    return str(uuid.uuid4())


class User(Base):
    """
    Deliberately minimal: email + hashed password. No refresh tokens,
    no email verification, no password reset -- out of scope per the brief.
    """
    __tablename__ = "users"

    id = Column(String(36), primary_key=True, default=_uuid)
    email = Column(String(255), unique=True, nullable=False, index=True)
    hashed_password = Column(String(255), nullable=False)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))

    submissions = relationship(
        "Submission", back_populates="user", cascade="all, delete-orphan"
    )


class Submission(Base):
    """
    One row per questionnaire run. We store the raw answers plus the
    structured output of every agent in the pipeline (not just the final
    answer) so a reviewer -- or the user -- can see exactly what each agent
    produced and where the Critic disagreed with the Matcher.
    """
    __tablename__ = "submissions"

    id = Column(String(36), primary_key=True, default=_uuid)
    user_id = Column(String(36), ForeignKey("users.id"), nullable=False, index=True)

    # Set when this submission is a "push back and re-run" of an earlier one.
    # Lets the frontend render a trail of how recommendations evolved across
    # rounds of user feedback rather than just overwriting the last result.
    parent_submission_id = Column(String(36), ForeignKey("submissions.id"), nullable=True)
    feedback_text = Column(Text, nullable=True)

    raw_answers = Column(JSON, nullable=False)

    profile_output = Column(JSON, nullable=True)      # Profile Analyst result
    matcher_output = Column(JSON, nullable=True)       # Career Matcher result
    critic_output = Column(JSON, nullable=True)        # Critic / Verifier result
    final_output = Column(JSON, nullable=True)         # Reconciled final result

    had_disagreement = Column(Boolean, default=False)
    error_message = Column(Text, nullable=True)  # populated if the pipeline failed

    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))

    user = relationship("User", back_populates="submissions")
