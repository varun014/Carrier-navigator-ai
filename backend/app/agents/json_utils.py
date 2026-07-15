"""
LLMs frequently wrap JSON in ```json ... ``` fences even when told not to,
and occasionally add a stray sentence before or after the object. This
module is the one place that turns "whatever text the model returned" into
a parsed dict, so every agent handles that edge case the same way.
"""
import json
import re


class AgentJSONError(Exception):
    """Raised when an agent's raw LLM output can't be turned into valid JSON."""

    def __init__(self, agent_name: str, raw_text: str, original_error: str):
        self.agent_name = agent_name
        self.raw_text = raw_text
        self.original_error = original_error
        super().__init__(
            f"{agent_name} did not return valid JSON: {original_error}"
        )


_FENCE_PATTERN = re.compile(r"```(?:json)?\s*([\s\S]*?)```", re.IGNORECASE)


def strip_code_fences(text: str) -> str:
    """Extracts the content of the first ```json ... ``` fence if present,
    otherwise returns the text unchanged (minus surrounding whitespace)."""
    match = _FENCE_PATTERN.search(text)
    if match:
        return match.group(1).strip()
    return text.strip()


def extract_first_json_object(text: str) -> str:
    """Fallback for when the model adds prose around the JSON without using
    a fence at all. Finds the first balanced {...} block."""
    start = text.find("{")
    if start == -1:
        return text
    depth = 0
    for i in range(start, len(text)):
        if text[i] == "{":
            depth += 1
        elif text[i] == "}":
            depth -= 1
            if depth == 0:
                return text[start : i + 1]
    return text[start:]


def parse_json_response(agent_name: str, raw_text: str) -> dict:
    """Best-effort recovery pipeline: try the raw text, then de-fenced text,
    then a balanced-brace extraction. Raises AgentJSONError only if all
    three attempts fail."""
    candidates = [raw_text]

    de_fenced = strip_code_fences(raw_text)
    if de_fenced != raw_text:
        candidates.append(de_fenced)

    candidates.append(extract_first_json_object(de_fenced))

    last_error = ""
    for candidate in candidates:
        try:
            return json.loads(candidate)
        except json.JSONDecodeError as exc:
            last_error = str(exc)
            continue

    raise AgentJSONError(agent_name, raw_text, last_error)
