from pydantic import ValidationError

from app.agents.json_utils import AgentJSONError, parse_json_response
from app.agents.llm_client import call_llm
from app.agents.schemas import CareerMatcherOutput, ProfileAnalystOutput

AGENT_NAME = "career_matcher"

SYSTEM_INSTRUCTION = """You are the Career Matcher agent in a career guidance pipeline.
You receive a structured profile (already interpreted by another agent) --
never raw user text. Propose 3 to 5 candidate career directions that fit
this profile, each with a short reasoning and a fit score from 0-100.
Be specific (e.g. "UX Researcher", not "something in design").

Respond with ONLY a single JSON object, no markdown fences, no commentary,
matching exactly this shape:
{
  "matches": [
    {"title": "...", "reasoning": "1-2 sentences", "fit_score": 0-100},
    ...
  ]
}"""


def run(profile: ProfileAnalystOutput, feedback: str | None = None) -> CareerMatcherOutput:
    user_prompt = (
        f"Interest tags: {profile.interest_tags}\n"
        f"Skill tags: {profile.skill_tags}\n"
        f"Work style: {profile.work_style_summary}\n"
        f"Things to avoid: {profile.avoid_tags}\n"
        f"Profile summary: {profile.profile_summary}\n"
    )
    if feedback:
        user_prompt += (
            f"\nThe user pushed back on a previous round of suggestions with this "
            f"feedback: \"{feedback}\". Take it seriously and adjust your matches "
            f"accordingly -- do not repeat a direction they've objected to without "
            f"clearly addressing their objection in the reasoning.\n"
        )

    raw_text = call_llm(SYSTEM_INSTRUCTION, user_prompt)
    data = parse_json_response(AGENT_NAME, raw_text)

    try:
        return CareerMatcherOutput.model_validate(data)
    except ValidationError as exc:
        raise AgentJSONError(AGENT_NAME, raw_text, str(exc)) from exc
