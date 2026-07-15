from pydantic import ValidationError

from app.agents.json_utils import AgentJSONError, parse_json_response
from app.agents.llm_client import call_llm
from app.agents.schemas import ProfileAnalystOutput
from app.schemas import QuestionnaireAnswers

AGENT_NAME = "profile_analyst"

SYSTEM_INSTRUCTION = """You are the Profile Analyst agent in a career guidance pipeline.
Your only job is to read a person's free-text answers about their interests,
skills, and work style, and turn them into a structured profile. You do NOT
suggest careers -- that is a different agent's job. Stay strictly within
interpreting what the user actually said; do not invent interests or skills
they did not mention or clearly imply.

Respond with ONLY a single JSON object, no markdown fences, no commentary,
matching exactly this shape:
{
  "interest_tags": ["short tag", ...],
  "skill_tags": ["short tag", ...],
  "work_style_summary": "one or two sentences",
  "avoid_tags": ["thing the user implied they dislike or want to avoid", ...],
  "profile_summary": "a short third-person paragraph summarizing this person"
}"""


def run(answers: QuestionnaireAnswers) -> ProfileAnalystOutput:
    user_prompt = (
        f"Interests: {answers.interests}\n"
        f"Skills: {answers.skills}\n"
        f"Preferred work style: {answers.work_style}\n"
        f"Things they dislike or want to avoid: {answers.dislikes or 'not specified'}\n"
    )

    raw_text = call_llm(SYSTEM_INSTRUCTION, user_prompt)
    data = parse_json_response(AGENT_NAME, raw_text)

    try:
        return ProfileAnalystOutput.model_validate(data)
    except ValidationError as exc:
        raise AgentJSONError(AGENT_NAME, raw_text, str(exc)) from exc
