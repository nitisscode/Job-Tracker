import uuid

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models


class JobApplication(models.Model):
    class WorkMode(models.TextChoices):
        REMOTE = "remote", "Remote"
        HYBRID = "hybrid", "Hybrid"
        ONSITE = "onsite", "Onsite"
        UNKNOWN = "unknown", "Unknown"

    class EmploymentType(models.TextChoices):
        FULL_TIME = "full_time", "Full time"
        PART_TIME = "part_time", "Part time"
        CONTRACT = "contract", "Contract"
        INTERNSHIP = "internship", "Internship"
        OTHER = "other", "Other"

    class Status(models.TextChoices):
        VISITED = "visited", "Visited"
        SAVED = "saved", "Saved"
        APPLIED = "applied", "Applied"
        INTERVIEWING = "interviewing", "Interviewing"
        OFFER = "offer", "Offer"
        REJECTED = "rejected", "Rejected"
        WITHDRAWN = "withdrawn", "Withdrawn"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="job_applications",
    )
    company_name = models.CharField(max_length=255)
    job_title = models.CharField(max_length=255)
    job_url = models.URLField(max_length=1000)
    normalized_url = models.CharField(max_length=1000)
    source = models.CharField(max_length=120, help_text="Job portal name or domain.")
    location = models.CharField(max_length=255, blank=True, default="")
    work_mode = models.CharField(max_length=16, choices=WorkMode.choices, default=WorkMode.UNKNOWN)
    employment_type = models.CharField(
        max_length=16,
        choices=EmploymentType.choices,
        default=EmploymentType.OTHER,
    )
    description = models.TextField(blank=True, default="")
    salary_min = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True)
    salary_max = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True)
    status = models.CharField(max_length=16, choices=Status.choices, default=Status.SAVED)
    applied_at = models.DateTimeField(null=True, blank=True)
    notes = models.TextField(blank=True, default="")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "jobs_job_application"
        ordering = ["-created_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["user", "normalized_url"],
                name="uniq_job_user_normalized_url",
            ),
        ]
        indexes = [
            models.Index(fields=["user", "status"]),
            models.Index(fields=["user", "source"]),
            models.Index(fields=["user", "created_at"]),
            models.Index(fields=["user", "updated_at"]),
        ]

    def clean(self):
        if self.salary_min is not None and self.salary_max is not None and self.salary_min > self.salary_max:
            raise ValidationError({"salary_min": "salary_min cannot be greater than salary_max."})

    def __str__(self) -> str:
        return f"{self.job_title} at {self.company_name}"


class ApplicationActivity(models.Model):
    class ActivityType(models.TextChoices):
        CREATED = "created", "Created"
        STATUS_CHANGED = "status_changed", "Status changed"
        NOTE = "note", "Note"
        UPDATED = "updated", "Updated"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    job = models.ForeignKey(JobApplication, on_delete=models.CASCADE, related_name="activities")
    activity_type = models.CharField(max_length=32, choices=ActivityType.choices)
    description = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "jobs_application_activity"
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["job", "created_at"]),
        ]

    def __str__(self) -> str:
        return f"{self.activity_type} for {self.job_id}"
