import pytest

from app.agents.json_utils import AgentJSONError, parse_json_response, strip_code_fences
from app.agents.schemas import ProfileAnalystOutput


def test_strip_code_fences_removes_markdown_json_fence():
    raw = '```json\n{"a": 1}\n```'
    assert strip_code_fences(raw) == '{"a": 1}'


def test_strip_code_fences_leaves_plain_json_unchanged():
    raw = '{"a": 1}'
    assert strip_code_fences(raw) == '{"a": 1}'


def test_parse_json_response_handles_fenced_json():
    raw = '```json\n{"a": 1, "b": [1, 2, 3]}\n```'
    data = parse_json_response("test_agent", raw)
    assert data == {"a": 1, "b": [1, 2, 3]}


def test_parse_json_response_handles_prose_wrapped_json():
    raw = 'Sure, here is the profile:\n{"a": 1}\nLet me know if you need changes!'
    data = parse_json_response("test_agent", raw)
    assert data == {"a": 1}


def test_parse_json_response_raises_agent_json_error_on_garbage():
    with pytest.raises(AgentJSONError):
        parse_json_response("test_agent", "this is not json at all")


def test_profile_analyst_output_rejects_missing_required_field():
    with pytest.raises(Exception):
        ProfileAnalystOutput.model_validate(
            {
                "interest_tags": ["design"],
                # missing skill_tags, work_style_summary, profile_summary
            }
        )


def test_profile_analyst_output_accepts_well_formed_data():
    profile = ProfileAnalystOutput.model_validate(
        {
            "interest_tags": ["design", "psychology"],
            "skill_tags": ["communication"],
            "work_style_summary": "Prefers collaborative, low-pressure environments.",
            "avoid_tags": ["heavy travel"],
            "profile_summary": "A collaborative, people-oriented individual.",
        }
    )
    assert profile.interest_tags == ["design", "psychology"]
