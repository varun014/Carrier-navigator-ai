"""
Single shared entry point for talking to the LLM. Every agent goes through
this function rather than calling the OpenRouter API directly, so retry
logic, logging, or a provider swap only has to happen in one place.
"""
import requests

from app.config import settings

_OPENROUTER_URL = "https://openrouter.ai/api/v1/chat/completions"


def call_llm(system_instruction: str, user_prompt: str, temperature: float = 0.4) -> str:
    """Sends one turn to an OpenRouter model and returns the raw text response.
    Raises RuntimeError if the call fails or comes back empty -- callers
    (the agent modules) decide how to surface that to the pipeline."""

    headers = {
    "Authorization": f"Bearer {settings.openrouter_api_key}",
    "Content-Type": "application/json",
    "HTTP-Referer": "http://localhost:5175",
    "X-Title": "Career Navigator",
}

    # Optional but recommended by OpenRouter for attribution/analytics.
    if getattr(settings, "openrouter_site_url", None):
        headers["HTTP-Referer"] = settings.openrouter_site_url
    if getattr(settings, "openrouter_app_name", None):
        headers["X-Title"] = settings.openrouter_app_name

    payload = {
        "model": settings.openrouter_model,
        "temperature": temperature,
        "messages": [
            {"role": "system", "content": system_instruction},
            {"role": "user", "content": user_prompt},
        ],
    }

    try:
        response = requests.post(_OPENROUTER_URL, headers=headers, json=payload, timeout=60)
        response.raise_for_status()
        data = response.json()
    except Exception as exc:  # network / API errors
        raise RuntimeError(f"OpenRouter API call failed: {exc}") from exc

    try:
        text = (data["choices"][0]["message"]["content"] or "").strip()
    except (KeyError, IndexError, TypeError) as exc:
        raise RuntimeError(f"OpenRouter returned an unexpected response shape: {data}") from exc

    if not text:
        raise RuntimeError("OpenRouter returned an empty response")
    return text