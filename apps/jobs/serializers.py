from rest_framework import serializers

from .models import ApplicationActivity, JobApplication


class JobApplicationSerializer(serializers.ModelSerializer):
    class Meta:
        model = JobApplication
        fields = (
            "id",
            "company_name",
            "job_title",
            "job_url",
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
            "created_at",
            "updated_at",
        )
        read_only_fields = ("id", "created_at", "updated_at")
        extra_kwargs = {"source": {"required": False, "allow_blank": True}}

    def validate(self, attrs):
        salary_min = attrs.get("salary_min", getattr(self.instance, "salary_min", None))
        salary_max = attrs.get("salary_max", getattr(self.instance, "salary_max", None))
        if salary_min is not None and salary_max is not None and salary_min > salary_max:
            raise serializers.ValidationError({"salary_min": "salary_min cannot be greater than salary_max."})
        return attrs


class ApplicationActivitySerializer(serializers.ModelSerializer):
    class Meta:
        model = ApplicationActivity
        fields = ("id", "activity_type", "description", "created_at")
        read_only_fields = ("id", "activity_type", "created_at")


class NoteSerializer(serializers.Serializer):
    description = serializers.CharField(max_length=5000)
