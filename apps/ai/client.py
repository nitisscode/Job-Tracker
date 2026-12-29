import json
import time
import urllib.error
import urllib.request

from django.conf import settings


class AiUnavailable(Exception):
    pass


class AiError(Exception):
    pass


def generate_text(prompt: str, system: str, json_mode: bool = False) -> str:
    api_key = getattr(settings, "GEMINI_API_KEY", "")
    if not api_key:
        raise AiUnavailable("Gemini API key is not configured.")

    base_url = getattr(settings, "GEMINI_API_URL", "").rstrip("/")
    if not base_url:
        raise AiUnavailable("Gemini API URL is not configured.")

    model = getattr(settings, "GEMINI_MODEL", "gemini-3.5-flash-lite")
    url = f"{base_url}/models/{model}:generateContent"
    payload = {
        "systemInstruction": {"parts": [{"text": system}]},
        "contents": [{"role": "user", "parts": [{"text": prompt}]}],
        "generationConfig": {
            "temperature": 0.3,
            "maxOutputTokens": 2048,
        },
    }
    if json_mode:
        payload["generationConfig"]["responseMimeType"] = "application/json"

    request = urllib.request.Request(
        url,
        data=json.dumps(payload).encode(),
        headers={
            "Content-Type": "application/json",
            "X-Goog-Api-Key": api_key,
            "User-Agent": "JobTracker/1.0",
        },
        method="POST",
    )
    body = _post(request)
    text = _response_text(body)
    if not text:
        raise AiError("Gemini returned an empty response.")
    return text


def _post(request: urllib.request.Request) -> dict:
    last_error: Exception | None = None
    for attempt in range(2):
        try:
            with urllib.request.urlopen(request, timeout=30) as response:
                return json.loads(response.read().decode())
        except urllib.error.HTTPError as exc:
            last_error = exc
            if exc.code in {429, 503} and attempt == 0:
                time.sleep(1)
                continue
            raise AiError(f"Gemini request failed ({exc.code}).") from exc
        except urllib.error.URLError as exc:
            raise AiError("Gemini could not be reached.") from exc
        except json.JSONDecodeError as exc:
            raise AiError("Gemini returned an invalid response.") from exc
    raise AiError("Gemini request failed.") from last_error


def _response_text(body: dict) -> str:
    candidates = body.get("candidates") or []
    if not candidates:
        return ""
    parts = ((candidates[0].get("content") or {}).get("parts")) or []
    chunks = [part.get("text", "") for part in parts if isinstance(part, dict)]
    return "".join(chunks).strip()
