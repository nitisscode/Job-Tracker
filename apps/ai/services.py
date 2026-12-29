import json

from apps.profiles.models import ApplicantProfile
from apps.profiles.services import get_or_create_profile, serialize_profile

from .client import AiError, generate_text

ANSWER_SYSTEM = (
    "You help a job applicant fill application forms. "
    "Use only the applicant profile and job details provided. "
    "Do not invent employers, degrees, skills, dates, salaries, or achievements. "
    "If a fact is missing, write a short honest answer that does not fabricate details. "
    "Keep answers concise and in first person. "
    "Return JSON only."
)

IMPROVE_SYSTEM = (
    "You rewrite job-application text for the same applicant. "
    "Keep every fact from the original text and profile. "
    "Do not invent employers, degrees, skills, dates, or achievements. "
    "Make the writing clear, professional, and specific. "
    "Return JSON only with a single text field."
)


def profile_context(user) -> dict:
    profile = get_or_create_profile(user)
    profile = ApplicantProfile.objects.prefetch_related("experiences", "education").get(pk=profile.pk)
    data = serialize_profile(user, profile)
    data.pop("missing_fields", None)
    data.pop("is_complete", None)
    data.pop("resume_name", None)
    data.pop("has_resume", None)
    return data


def generate_answers(user, questions: list[dict], job: dict) -> list[dict]:
    prompt = {
        "profile": profile_context(user),
        "job": {
            "job_title": job.get("job_title") or "",
            "company_name": job.get("company_name") or "",
            "job_url": job.get("job_url") or "",
            "job_description": (job.get("job_description") or "")[:6000],
        },
        "questions": questions,
        "instructions": (
            "For each question, write an answer. "
            "If current_value is present, improve that text for the question. "
            "Return {\"answers\": [{\"index\": 0, \"question\": \"...\", \"answer\": \"...\"}]} "
            "with one item per question, using the same index values."
        ),
    }
    raw = generate_text(json.dumps(prompt), ANSWER_SYSTEM, json_mode=True)
    parsed = _parse_json(raw)
    answers = parsed.get("answers") if isinstance(parsed, dict) else None
    if not isinstance(answers, list):
        raise AiError("Gemini returned an unexpected answer format.")

    by_index = {}
    for item in answers:
        if not isinstance(item, dict):
            continue
        try:
            index = int(item.get("index"))
        except (TypeError, ValueError):
            continue
        answer = str(item.get("answer") or "").strip()
        if answer:
            by_index[index] = answer

    results = []
    for question in questions:
        answer = by_index.get(question["index"], "")
        if answer:
            results.append(
                {
                    "index": question["index"],
                    "question": question["question"],
                    "answer": answer[:4000],
                }
            )
    if not results:
        raise AiError("Gemini did not return usable answers.")
    return results


def improve_text(user, kind: str, text: str, company_name: str = "", job_title: str = "") -> str:
    prompt = {
        "kind": kind,
        "text": text,
        "company_name": company_name,
        "job_title": job_title,
        "profile": profile_context(user),
        "instructions": (
            "If text is empty, write a new description from the profile. "
            "If text is present, improve it. "
            "Return {\"text\": \"...\"}."
        ),
    }
    raw = generate_text(json.dumps(prompt), IMPROVE_SYSTEM, json_mode=True)
    parsed = _parse_json(raw)
    improved = str(parsed.get("text") or "").strip() if isinstance(parsed, dict) else ""
    if not improved:
        raise AiError("Gemini did not return improved text.")
    return improved[:4000]


def _parse_json(raw: str):
    cleaned = raw.strip()
    if cleaned.startswith("```"):
        cleaned = cleaned.strip("`")
        if cleaned.lower().startswith("json"):
            cleaned = cleaned[4:]
        cleaned = cleaned.strip()
    try:
        return json.loads(cleaned)
    except json.JSONDecodeError as exc:
        start = cleaned.find("{")
        end = cleaned.rfind("}")
        if start == -1 or end == -1 or end <= start:
            raise AiError("Gemini returned an unexpected answer format.") from exc
        try:
            return json.loads(cleaned[start : end + 1])
        except json.JSONDecodeError as nested:
            raise AiError("Gemini returned an unexpected answer format.") from nested
