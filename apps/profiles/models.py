import uuid

from django.conf import settings
from django.db import models


def resume_upload_to(instance, filename: str) -> str:
    return f"resumes/{instance.user_id}/{filename}"


class ApplicantProfile(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="applicant_profile",
    )
    phone = models.CharField(max_length=32, blank=True, default="")
    location = models.CharField(max_length=255, blank=True, default="")
    current_title = models.CharField(max_length=255, blank=True, default="")
    current_salary = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True)
    expected_salary = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True)
    years_of_experience = models.PositiveSmallIntegerField(null=True, blank=True)
    about = models.TextField(blank=True, default="")
    linkedin_url = models.URLField(max_length=500, blank=True, default="")
    github_url = models.URLField(max_length=500, blank=True, default="")
    portfolio_url = models.URLField(max_length=500, blank=True, default="")
    skills = models.JSONField(default=list, blank=True)
    resume = models.FileField(upload_to=resume_upload_to, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "profiles_applicant_profile"

    def __str__(self) -> str:
        return f"Profile for {self.user.email}"


class StoredFile(models.Model):
    """File contents kept in the database when local disk storage is not persistent."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=255, unique=True)
    content = models.BinaryField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "profiles_stored_file"

    def __str__(self) -> str:
        return self.name


class WorkExperience(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    profile = models.ForeignKey(ApplicantProfile, on_delete=models.CASCADE, related_name="experiences")
    company_name = models.CharField(max_length=255)
    job_title = models.CharField(max_length=255)
    location = models.CharField(max_length=255, blank=True, default="")
    start_date = models.DateField(null=True, blank=True)
    end_date = models.DateField(null=True, blank=True)
    is_current = models.BooleanField(default=False)
    description = models.TextField(blank=True, default="")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "profiles_work_experience"
        ordering = ["-is_current", "-start_date", "-created_at"]

    def __str__(self) -> str:
        return f"{self.job_title} at {self.company_name}"


class Education(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    profile = models.ForeignKey(ApplicantProfile, on_delete=models.CASCADE, related_name="education")
    school = models.CharField(max_length=255)
    degree = models.CharField(max_length=255, blank=True, default="")
    field_of_study = models.CharField(max_length=255, blank=True, default="")
    start_year = models.PositiveSmallIntegerField(null=True, blank=True)
    end_year = models.PositiveSmallIntegerField(null=True, blank=True)
    description = models.TextField(blank=True, default="")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "profiles_education"
        ordering = ["-end_year", "-start_year", "-created_at"]

    def __str__(self) -> str:
        return self.school
