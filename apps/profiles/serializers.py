from rest_framework import serializers

from .models import Education, WorkExperience


class WorkExperienceSerializer(serializers.ModelSerializer):
    class Meta:
        model = WorkExperience
        fields = (
            "company_name",
            "job_title",
            "location",
            "start_date",
            "end_date",
            "is_current",
            "description",
        )

    def validate(self, attrs):
        start = attrs.get("start_date")
        end = attrs.get("end_date")
        if attrs.get("is_current"):
            attrs["end_date"] = None
        elif start and end and end < start:
            raise serializers.ValidationError({"end_date": "Ended from must be on or after started from."})
        return attrs


class EducationSerializer(serializers.ModelSerializer):
    class Meta:
        model = Education
        fields = (
            "school",
            "degree",
            "field_of_study",
            "start_year",
            "end_year",
            "description",
        )


class ProfileUpdateSerializer(serializers.Serializer):
    first_name = serializers.CharField(required=False, allow_blank=True, max_length=150)
    last_name = serializers.CharField(required=False, allow_blank=True, max_length=150)
    phone = serializers.CharField(required=False, allow_blank=True, max_length=32)
    location = serializers.CharField(required=False, allow_blank=True, max_length=255)
    current_title = serializers.CharField(required=False, allow_blank=True, max_length=255)
    current_salary = serializers.DecimalField(
        required=False, allow_null=True, max_digits=12, decimal_places=2, min_value=0
    )
    expected_salary = serializers.DecimalField(
        required=False, allow_null=True, max_digits=12, decimal_places=2, min_value=0
    )
    years_of_experience = serializers.IntegerField(required=False, allow_null=True, min_value=0, max_value=60)
    about = serializers.CharField(required=False, allow_blank=True)
    linkedin_url = serializers.URLField(required=False, allow_blank=True, max_length=500)
    github_url = serializers.URLField(required=False, allow_blank=True, max_length=500)
    portfolio_url = serializers.URLField(required=False, allow_blank=True, max_length=500)
    skills = serializers.ListField(
        child=serializers.CharField(max_length=80, allow_blank=True),
        required=False,
        allow_empty=True,
        max_length=40,
    )
    experiences = WorkExperienceSerializer(many=True, required=False)
    education = EducationSerializer(many=True, required=False)

    def validate_skills(self, value):
        skills = []
        seen = set()
        for item in value:
            skill = item.strip()
            key = skill.lower()
            if not skill or key in seen:
                continue
            seen.add(key)
            skills.append(skill)
        return skills
