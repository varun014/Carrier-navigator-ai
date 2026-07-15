import json
from typing import Iterator

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session

from app.agents.orchestrator import run_pipeline
from app.auth import get_current_user
from app.database import get_db
from app.models import Submission, User
from app.schemas import AnalyzeRequest, SubmissionOut

router = APIRouter(prefix="/api/career", tags=["career"])


def _sse_event(event_type: str, data: dict) -> str:
    """Frames one event as a text/event-stream message. The frontend reads
    these with a manual fetch + ReadableStream reader (see api/client.ts)
    rather than EventSource, since EventSource can't send an Authorization
    header or a POST body."""
    return f"event: {event_type}\ndata: {json.dumps(data)}\n\n"


@router.post("/analyze")
def analyze(
    payload: AnalyzeRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Streams live progress from the three-agent pipeline, then persists
    the finished (or failed) run as a Submission row.

    If `parent_submission_id` is set, this is a "push back and re-run":
    we reuse that submission's Profile Analyst output instead of
    re-deriving it, and pass the user's feedback text into the Matcher and
    Critic prompts.
    """
    cached_profile = None
    if payload.parent_submission_id:
        parent = (
            db.query(Submission)
            .filter(
                Submission.id == payload.parent_submission_id,
                Submission.user_id == current_user.id,
            )
            .first()
        )
        if not parent:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Original submission not found.",
            )
        cached_profile = parent.profile_output

    def event_stream() -> Iterator[str]:
        final_payload = None
        error_payload = None

        for event in run_pipeline(
            payload.answers, feedback=payload.feedback, cached_profile=cached_profile
        ):
            if event["type"] == "final":
                final_payload = event
            elif event["type"] == "error":
                error_payload = event
            yield _sse_event(event["type"], event)

        # Persist the outcome (success or failure) once the stream ends, so
        # a crashed run still shows up in the user's history instead of
        # vanishing silently.
        submission = Submission(
            user_id=current_user.id,
            parent_submission_id=payload.parent_submission_id,
            feedback_text=payload.feedback,
            raw_answers=payload.answers.model_dump(),
        )
        if final_payload:
            submission.profile_output = final_payload["profile_output"]
            submission.matcher_output = final_payload["matcher_output"]
            submission.critic_output = final_payload["critic_output"]
            submission.final_output = final_payload["output"]
            submission.had_disagreement = final_payload["output"]["had_disagreement"]
        elif error_payload:
            submission.error_message = f"[{error_payload['agent']}] {error_payload['message']}"

        db.add(submission)
        db.commit()
        db.refresh(submission)

        yield _sse_event("saved", {"submission_id": submission.id})

    return StreamingResponse(event_stream(), media_type="text/event-stream")


@router.get("/submissions", response_model=list[SubmissionOut])
def list_submissions(
    db: Session = Depends(get_db), current_user: User = Depends(get_current_user)
):
    return (
        db.query(Submission)
        .filter(Submission.user_id == current_user.id)
        .order_by(Submission.created_at.desc())
        .all()
    )


@router.get("/submissions/{submission_id}", response_model=SubmissionOut)
def get_submission(
    submission_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    submission = (
        db.query(Submission)
        .filter(Submission.id == submission_id, Submission.user_id == current_user.id)
        .first()
    )
    if not submission:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Not found.")
    return submission
