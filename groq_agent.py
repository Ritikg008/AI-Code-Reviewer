import json
import time
import os

from dotenv import load_dotenv
from groq import Groq, APIStatusError, AuthenticationError, RateLimitError

from prompts import SECURITY_PROMPT, PERFORMANCE_PROMPT, QUALITY_PROMPT

load_dotenv()

_MODEL = "llama-3.3-70b-versatile"

_PASSES: list[tuple[str, str]] = [
    ("security", SECURITY_PROMPT),
    ("performance", PERFORMANCE_PROMPT),
    ("quality", QUALITY_PROMPT),
]

_FALLBACK_RESULT = {"issues": [], "score": 50}


def _parse_json_response(raw: str) -> dict:
    text = raw.strip()
    # Strip markdown code fences if the model ignores the instruction
    if text.startswith("```"):
        text = text.split("```")[1]
        if text.startswith("json"):
            text = text[4:]
    try:
        return json.loads(text.strip())
    except json.JSONDecodeError:
        return dict(_FALLBACK_RESULT)


def _run_pass(client: Groq, prompt_template: str, code: str) -> dict:
    prompt = prompt_template.format(code=code)
    try:
        response = client.chat.completions.create(
            model=_MODEL,
            messages=[{"role": "user", "content": prompt}],
        )
        raw = response.choices[0].message.content or ""
        return _parse_json_response(raw)
    except RateLimitError:
        time.sleep(5)
        response = client.chat.completions.create(
            model=_MODEL,
            messages=[{"role": "user", "content": prompt}],
        )
        raw = response.choices[0].message.content or ""
        return _parse_json_response(raw)
    except APIStatusError as exc:
        if exc.status_code == 413:
            raise ValueError(
                "The code is too large for the Groq free tier (token limit exceeded). "
                "Try a smaller snippet or a repo with fewer/shorter files."
            ) from exc
        raise


def run_analysis(code: str, api_key: str = "") -> dict:
    resolved_key = api_key or os.getenv("GROQ_API_KEY", "")
    if not resolved_key:
        raise ValueError(
            "No Groq API key provided. "
            "Pass it as a parameter or set GROQ_API_KEY in your .env file."
        )

    try:
        client = Groq(api_key=resolved_key)
    except Exception as exc:
        raise ValueError(f"Failed to initialize Groq client: {exc}") from exc

    results: dict[str, dict] = {}

    for label, prompt_template in _PASSES:
        try:
            results[label] = _run_pass(client, prompt_template, code)
        except AuthenticationError:
            raise ValueError(
                "Invalid Groq API key. "
                "Please check your GROQ_API_KEY value and try again."
            )
        except RateLimitError:
            # Retry already exhausted inside _run_pass; surface as a clear error
            raise ValueError(
                "Groq rate limit exceeded. Please wait a moment and try again."
            )

    scores = [results[label].get("score", 50) for label, _ in _PASSES]
    overall = round(sum(scores) / len(scores))

    return {
        "security": results["security"],
        "performance": results["performance"],
        "quality": results["quality"],
        "overall_score": overall,
    }
