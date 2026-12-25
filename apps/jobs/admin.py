from django.contrib import admin

from .models import ApplicationActivity, JobApplication


class ApplicationActivityInline(admin.TabularInline):
    model = ApplicationActivity
    extra = 0
    readonly_fields = ("activity_type", "description", "created_at")


@admin.register(JobApplication)
class JobApplicationAdmin(admin.ModelAdmin):
    list_display = ("job_title", "company_name", "user", "source", "status", "created_at")
    list_filter = ("status", "work_mode", "employment_type")
    search_fields = ("job_title", "company_name", "source", "user__email")
    readonly_fields = ("id", "normalized_url", "created_at", "updated_at")
    inlines = [ApplicationActivityInline]


@admin.register(ApplicationActivity)
class ApplicationActivityAdmin(admin.ModelAdmin):
    list_display = ("job", "activity_type", "created_at")
    list_filter = ("activity_type",)
