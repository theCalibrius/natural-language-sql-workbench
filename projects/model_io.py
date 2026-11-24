"""The provider boundary returns text; application code owns JSON and schema validation."""
import json
import os


def hosted_reply(instructions: str, payload: dict) -> str:
    if not os.getenv("OPENAI_API_KEY"):
        raise ValueError("Set OPENAI_API_KEY for hosted mode.")
    try:
        from openai import APIError, OpenAI
    except ImportError as exc:
        raise ValueError("Install the optional OpenAI SDK for hosted mode.") from exc
    try:
        result = OpenAI(timeout=30, max_retries=1).chat.completions.create(
            model=os.getenv("CHAT_MODEL") or "gpt-4o-mini",
            messages=[{"role": "system", "content": instructions},
                      {"role": "user", "content": json.dumps(payload)}],
            response_format={"type": "json_object"})
        if not result.choices or not result.choices[0].message.content:
            raise ValueError("The chat provider returned no text.")
        return result.choices[0].message.content
    except APIError as exc:
        raise ValueError("The provider request failed. Check access and model configuration.") from exc


def object_from(raw: str) -> dict:
    if not isinstance(raw, str) or len(raw) > 16000:
        raise ValueError("Expected a bounded JSON response.")
    try:
        value = json.loads(raw)
    except (ValueError, RecursionError) as exc:
        raise ValueError("The model returned invalid JSON.") from exc
    if not isinstance(value, dict):
        raise ValueError("Expected a JSON object.")
    return value


def validate_question(question):
    if not isinstance(question, str) or not question.strip() or len(question) > 1000:
        raise ValueError("Enter a question of 1 to 1000 characters.")
