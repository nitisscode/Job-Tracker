from datetime import timedelta

from django.db import transaction
from django.utils import timezone

from apps.accounts.models import User

from .models import ApplicantProfile, Education, WorkExperience

RESUME_EXTENSIONS = {".pdf", ".doc", ".docx"}
RESUME_MAX_BYTES = 5 * 1024 * 1024


def get_or_create_profile(user: User) -> ApplicantProfile:
    profile, _ = ApplicantProfile.objects.get_or_create(user=user)
    return profile


def missing_profile_fields(user: User, profile: ApplicantProfile) -> list[str]:
    missing = []
    if not user.first_name.strip():
        missing.append("first_name")
    if not user.last_name.strip():
        missing.append("last_name")
    if not profile.phone.strip():
        missing.append("phone")
    if not profile.location.strip():
        missing.append("location")
    if not profile.about.strip():
        missing.append("about")
    if not profile.resume:
        missing.append("resume")
    if not profile.experiences.exists():
        missing.append("experiences")
    return missing


def calculate_years_of_experience(experiences, today=None) -> int | None:
    today = today or timezone.localdate()
    ranges = []
    for item in experiences:
        if not item.start_date:
            continue
        if item.is_current:
            end = today
        elif item.end_date:
            end = item.end_date
        else:
            continue
        if end < item.start_date:
            continue
        ranges.append((item.start_date, end))
    if not ranges:
        return None

    ranges.sort()
    merged = []
    for start, end in ranges:
        if merged and start <= merged[-1][1] + timedelta(days=1):
            merged[-1] = (merged[-1][0], max(merged[-1][1], end))
        else:
            merged.append((start, end))
    total_days = sum((end - start).days for start, end in merged)
    return min(60, total_days // 365)


def serialize_profile(user: User, profile: ApplicantProfile) -> dict:
    missing = missing_profile_fields(user, profile)
    resume_name = profile.resume.name.rsplit("/", 1)[-1] if profile.resume else ""
    return {
        "first_name": user.first_name,
        "last_name": user.last_name,
        "email": user.email,
        "phone": profile.phone,
        "location": profile.location,
        "current_title": profile.current_title,
        "current_salary": str(profile.current_salary) if profile.current_salary is not None else None,
        "expected_salary": str(profile.expected_salary) if profile.expected_salary is not None else None,
        "years_of_experience": calculate_years_of_experience(profile.experiences.all()),
        "about": profile.about,
        "linkedin_url": profile.linkedin_url,
        "github_url": profile.github_url,
        "portfolio_url": profile.portfolio_url,
        "skills": list(profile.skills or []),
        "resume_name": resume_name,
        "has_resume": bool(profile.resume),
        "experiences": [
            {
                "id": str(item.id),
                "company_name": item.company_name,
                "job_title": item.job_title,
                "location": item.location,
                "start_date": item.start_date.isoformat() if item.start_date else None,
                "end_date": item.end_date.isoformat() if item.end_date else None,
                "is_current": item.is_current,
                "description": item.description,
            }
            for item in profile.experiences.all()
        ],
        "education": [
            {
                "id": str(item.id),
                "school": item.school,
                "degree": item.degree,
                "field_of_study": item.field_of_study,
                "start_year": item.start_year,
                "end_year": item.end_year,
                "description": item.description,
            }
            for item in profile.education.all()
        ],
        "missing_fields": missing,
        "is_complete": not missing,
    }


@transaction.atomic
def update_profile(user: User, **data) -> ApplicantProfile:
    profile = get_or_create_profile(user)
    user_fields = {}
    if "first_name" in data:
        user_fields["first_name"] = data.pop("first_name")
    if "last_name" in data:
        user_fields["last_name"] = data.pop("last_name")
    if user_fields:
        for key, value in user_fields.items():
            setattr(user, key, value)
        user.save(update_fields=[*user_fields.keys()])

    experiences = data.pop("experiences", None)
    education = data.pop("education", None)
    data.pop("years_of_experience", None)
    for field in (
        "phone",
        "location",
        "current_title",
        "current_salary",
        "expected_salary",
        "about",
        "linkedin_url",
        "github_url",
        "portfolio_url",
        "skills",
    ):
        if field in data:
            setattr(profile, field, data[field])
    profile.save()

    if experiences is not None:
        profile.experiences.all().delete()
        WorkExperience.objects.bulk_create(
            [WorkExperience(profile=profile, **item) for item in experiences]
        )
    if education is not None:
        profile.education.all().delete()
        Education.objects.bulk_create([Education(profile=profile, **item) for item in education])

    profile.years_of_experience = calculate_years_of_experience(profile.experiences.all())
    profile.save(update_fields=["years_of_experience", "updated_at"])
    return profile
