"""
Owns the actual multi-agent handoff: Profile Analyst -> Career Matcher ->
Critic -> reconciled final result. Each agent only ever sees the structured
JSON output of the previous stage (or, for the Critic, the structured
Matcher output *plus* the original raw answers -- it deliberately does not
see the Profile Analyst's interpretation, so it can catch cases where the
Analyst's interpretation itself drifted from what the user said).

This is a generator so the API layer can stream "agent X is running / done"
events to the frontend as they happen, which is what drives the status
indicator and the waypoint trail in the UI.
"""
from typing import Any, Iterator

from app.agents import career_matcher, critic, profile_analyst
from app.agents.json_utils import AgentJSONError
from app.agents.schemas import CareerMatcherOutput, CriticOutput, ProfileAnalystOutput
from app.schemas import QuestionnaireAnswers


class PipelineError(Exception):
    def __init__(self, agent: str, message: str):
        self.agent = agent
        self.message = message
        super().__init__(f"[{agent}] {message}")


def _reconcile(
    matcher_output: CareerMatcherOutput, critic_output: CriticOutput
) -> dict[str, Any]:
    """Merges the Matcher's proposals with the Critic's verdicts into one
    final, honest result. Nothing the Critic disagreed with is silently
    dropped -- rejected/revised matches stay in the list, flagged."""
    verdicts_by_title = {v.title: v for v in critic_output.verdicts}

    reconciled = []
    had_disagreement = False

    for match in matcher_output.matches:
        verdict = verdicts_by_title.get(match.title)

        if verdict is None:
            reconciled.append(
                {
                    "title": match.title,
                    "reasoning": match.reasoning,
                    "original_fit_score": match.fit_score,
                    "final_fit_score": match.fit_score,
                    "verdict": "unverified",
                    "critic_note": "The Critic agent did not return a verdict for this match.",
                    "disagreement": True,
                }
            )
            had_disagreement = True
            continue

        if verdict.verdict == "confirmed":
            reconciled.append(
                {
                    "title": match.title,
                    "reasoning": match.reasoning,
                    "original_fit_score": match.fit_score,
                    "final_fit_score": match.fit_score,
                    "verdict": "confirmed",
                    "critic_note": verdict.note,
                    "disagreement": False,
                }
            )
        elif verdict.verdict == "revised":
            had_disagreement = True
            reconciled.append(
                {
                    "title": match.title,
                    "reasoning": match.reasoning,
                    "original_fit_score": match.fit_score,
                    "final_fit_score": verdict.revised_fit_score
                    if verdict.revised_fit_score is not None
                    else match.fit_score,
                    "verdict": "revised",
                    "critic_note": verdict.note,
                    "disagreement": True,
                }
            )
        else:  # rejected
            had_disagreement = True
            reconciled.append(
                {
                    "title": match.title,
                    "reasoning": match.reasoning,
                    "original_fit_score": match.fit_score,
                    "final_fit_score": None,
                    "verdict": "rejected",
                    "critic_note": verdict.note,
                    "disagreement": True,
                }
            )

    # Recommended-first ordering: confirmed/revised by score, rejected last.
    reconciled.sort(
        key=lambda r: (
            r["verdict"] == "rejected",
            -(r["final_fit_score"] or -1),
        )
    )

    return {
        "results": reconciled,
        "had_disagreement": had_disagreement,
        "overall_note": critic_output.overall_note,
    }


def run_pipeline(
    answers: QuestionnaireAnswers,
    feedback: str | None = None,
    cached_profile: dict[str, Any] | None = None,
) -> Iterator[dict[str, Any]]:
    """Yields progress events as plain dicts:
      {"type": "status", "agent": ..., "state": "running"|"done", "output": {...}?}
      {"type": "error", "agent": ..., "message": ...}
      {"type": "final", "output": {...}}
    The caller (the SSE route) is responsible for framing these as
    text/event-stream messages.

    If `cached_profile` is provided (the "push back and re-run" feature),
    the Profile Analyst step is skipped entirely and reuses that profile --
    the user's base profile hasn't changed, only their reaction to the
    recommendations, so re-running it would just waste a call and risk
    drifting the profile for no reason.
    """
    # ---- Agent 1: Profile Analyst ----
    if cached_profile is not None:
        profile = ProfileAnalystOutput.model_validate(cached_profile)
        yield {
            "type": "status",
            "agent": "profile_analyst",
            "state": "done",
            "output": profile.model_dump(),
            "reused": True,
        }
    else:
        yield {"type": "status", "agent": "profile_analyst", "state": "running"}
        try:
            profile = profile_analyst.run(answers)
        except AgentJSONError as exc:
            yield {
                "type": "error",
                "agent": "profile_analyst",
                "message": f"Could not parse a valid profile from the model's response: {exc.original_error}",
            }
            return
        except RuntimeError as exc:
            yield {"type": "error", "agent": "profile_analyst", "message": str(exc)}
            return
        yield {
            "type": "status",
            "agent": "profile_analyst",
            "state": "done",
            "output": profile.model_dump(),
        }

    # ---- Agent 2: Career Matcher ----
    yield {"type": "status", "agent": "career_matcher", "state": "running"}
    try:
        matcher_output: CareerMatcherOutput = career_matcher.run(profile, feedback=feedback)
    except AgentJSONError as exc:
        yield {
            "type": "error",
            "agent": "career_matcher",
            "message": f"Could not parse valid matches from the model's response: {exc.original_error}",
        }
        return
    except RuntimeError as exc:
        yield {"type": "error", "agent": "career_matcher", "message": str(exc)}
        return
    yield {
        "type": "status",
        "agent": "career_matcher",
        "state": "done",
        "output": matcher_output.model_dump(),
    }

    # ---- Agent 3: Critic / Verifier ----
    yield {"type": "status", "agent": "critic", "state": "running"}
    try:
        critic_output: CriticOutput = critic.run(answers, matcher_output, feedback=feedback)
    except AgentJSONError as exc:
        yield {
            "type": "error",
            "agent": "critic",
            "message": f"Could not parse a valid critique from the model's response: {exc.original_error}",
        }
        return
    except RuntimeError as exc:
        yield {"type": "error", "agent": "critic", "message": str(exc)}
        return
    yield {
        "type": "status",
        "agent": "critic",
        "state": "done",
        "output": critic_output.model_dump(),
    }

    # ---- Reconciliation ----
    final = _reconcile(matcher_output, critic_output)
    yield {
        "type": "final",
        "output": final,
        "profile_output": profile.model_dump(),
        "matcher_output": matcher_output.model_dump(),
        "critic_output": critic_output.model_dump(),
    }
