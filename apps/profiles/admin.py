from django.contrib import admin

from .models import ApplicantProfile, Education, WorkExperience


class WorkExperienceInline(admin.TabularInline):
    model = WorkExperience
    extra = 0


class EducationInline(admin.TabularInline):
    model = Education
    extra = 0


@admin.register(ApplicantProfile)
class ApplicantProfileAdmin(admin.ModelAdmin):
    list_display = ("user", "phone", "location", "current_title", "updated_at")
    search_fields = ("user__email", "phone", "location")
    inlines = [WorkExperienceInline, EducationInline]
