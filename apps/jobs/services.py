from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.db.models import Count
from django.utils import timezone

from .cache import invalidate_stats_cache
from .models import ApplicationActivity, JobApplication
from .utils import normalize_job_url, source_from_url


def _validate_salary(salary_min, salary_max) -> None:
    if salary_min is not None and salary_max is not None and salary_min > salary_max:
        raise ValidationError({"salary_min": "salary_min cannot be greater than salary_max."})


@transaction.atomic
def create_job(*, user, **data) -> JobApplication:
    job_url = data["job_url"]
    normalized_url = normalize_job_url(job_url)
    _validate_salary(data.get("salary_min"), data.get("salary_max"))

    if JobApplication.objects.filter(user=user, normalized_url=normalized_url).exists():
        raise ValidationError({"job_url": "This job is already saved."})

    source = (data.get("source") or "").strip() or source_from_url(job_url)
    status = data.get("status") or JobApplication.Status.SAVED
    applied_at = data.get("applied_at")
    if status == JobApplication.Status.APPLIED and applied_at is None:
        applied_at = timezone.now()

    try:
        job = JobApplication.objects.create(
            user=user,
            company_name=data["company_name"],
            job_title=data["job_title"],
            job_url=job_url,
            normalized_url=normalized_url,
            source=source,
            location=data.get("location", ""),
            work_mode=data.get("work_mode") or JobApplication.WorkMode.UNKNOWN,
            employment_type=data.get("employment_type") or JobApplication.EmploymentType.OTHER,
            description=data.get("description", ""),
            salary_min=data.get("salary_min"),
            salary_max=data.get("salary_max"),
            status=status,
            applied_at=applied_at,
            notes=data.get("notes", ""),
        )
    except IntegrityError as exc:
        raise ValidationError({"job_url": "This job is already saved."}) from exc

    ApplicationActivity.objects.create(
        job=job,
        activity_type=ApplicationActivity.ActivityType.CREATED,
        description=f"Job saved from {job.source}.",
    )
    invalidate_stats_cache(user.id)
    return job


@transaction.atomic
def update_job(*, job: JobApplication, **data) -> JobApplication:
    previous_status = job.status
    if "job_url" in data and data["job_url"]:
        normalized_url = normalize_job_url(data["job_url"])
        duplicate = (
            JobApplication.objects.filter(user=job.user, normalized_url=normalized_url)
            .exclude(pk=job.pk)
            .exists()
        )
        if duplicate:
            raise ValidationError({"job_url": "This job is already saved."})
        job.normalized_url = normalized_url
        job.job_url = data["job_url"]
        if not data.get("source"):
            job.source = source_from_url(data["job_url"])

    salary_min = data.get("salary_min", job.salary_min)
    salary_max = data.get("salary_max", job.salary_max)
    _validate_salary(salary_min, salary_max)

    for field in (
        "company_name",
        "job_title",
        "source",
        "location",
        "work_mode",
        "employment_type",
        "description",
        "salary_min",
        "salary_max",
        "status",
        "applied_at",
        "notes",
    ):
        if field in data:
            setattr(job, field, data[field])

    if job.status == JobApplication.Status.APPLIED and job.applied_at is None:
        job.applied_at = timezone.now()

    job.save()

    if "status" in data and data["status"] != previous_status:
        ApplicationActivity.objects.create(
            job=job,
            activity_type=ApplicationActivity.ActivityType.STATUS_CHANGED,
            description=f"Status changed from {previous_status} to {job.status}.",
        )
    else:
        ApplicationActivity.objects.create(
            job=job,
            activity_type=ApplicationActivity.ActivityType.UPDATED,
            description="Job details updated.",
        )

    invalidate_stats_cache(job.user_id)
    return job


@transaction.atomic
def delete_job(*, job: JobApplication) -> None:
    user_id = job.user_id
    job.delete()
    invalidate_stats_cache(user_id)


@transaction.atomic
def add_note(*, job: JobApplication, description: str) -> ApplicationActivity:
    activity = ApplicationActivity.objects.create(
        job=job,
        activity_type=ApplicationActivity.ActivityType.NOTE,
        description=description,
    )
    return activity


def dashboard_stats(user) -> dict:
    qs = JobApplication.objects.filter(user=user)
    counts = {choice: 0 for choice, _ in JobApplication.Status.choices}
    for row in qs.values("status").annotate(count=Count("id")):
        counts[row["status"]] = row["count"]
    return {
        "total": qs.count(),
        "by_status": counts,
    }
