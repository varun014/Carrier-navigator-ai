from pydantic import ValidationError

from app.agents.json_utils import AgentJSONError, parse_json_response
from app.agents.llm_client import call_llm
from app.agents.schemas import CareerMatcherOutput, CriticOutput
from app.schemas import QuestionnaireAnswers

AGENT_NAME = "critic"

SYSTEM_INSTRUCTION = """You are the Critic / Verifier agent in a career guidance pipeline.
You receive the user's ORIGINAL raw answers (not the intermediate profile)
plus the Career Matcher agent's proposed matches. Your job is to sanity-check
every match directly against what the user actually said, independent of
whatever the Profile Analyst inferred. Be skeptical: if a match doesn't
clearly follow from the user's own words, flag it.

For each match, give a verdict:
- "confirmed": clearly supported by the user's answers.
- "revised": partially supported -- give a revised_fit_score you consider
  more honest, and explain why in the note.
- "rejected": not actually supported by what the user said, even if it
  sounds plausible in general.

Respond with ONLY a single JSON object, no markdown fences, no commentary,
matching exactly this shape:
{
  "verdicts": [
    {"title": "must match a match title exactly", "verdict": "confirmed|revised|rejected",
     "note": "1-2 sentences citing the user's own words", "revised_fit_score": 0-100 or null},
    ...
  ],
  "overall_note": "1-2 sentences on the overall quality of the Matcher's output"
}"""


def run(
    answers: QuestionnaireAnswers,
    matcher_output: CareerMatcherOutput,
    feedback: str | None = None,
) -> CriticOutput:
    matches_text = "\n".join(
        f"- {m.title} (fit_score={m.fit_score}): {m.reasoning}"
        for m in matcher_output.matches
    )
    user_prompt = (
        f"User's original answers:\n"
        f"Interests: {answers.interests}\n"
        f"Skills: {answers.skills}\n"
        f"Preferred work style: {answers.work_style}\n"
        f"Dislikes: {answers.dislikes or 'not specified'}\n\n"
        f"Career Matcher's proposed matches:\n{matches_text}\n"
    )
    if feedback:
        user_prompt += (
            f"\nThe user gave this feedback on a previous round: \"{feedback}\". "
            f"Factor this into your verdicts -- a match that ignores clearly-stated "
            f"feedback should not be 'confirmed'.\n"
        )

    raw_text = call_llm(SYSTEM_INSTRUCTION, user_prompt)
    data = parse_json_response(AGENT_NAME, raw_text)

    try:
        return CriticOutput.model_validate(data)
    except ValidationError as exc:
        raise AgentJSONError(AGENT_NAME, raw_text, str(exc)) from exc
