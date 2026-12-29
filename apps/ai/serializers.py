from rest_framework import serializers


class QuestionSerializer(serializers.Serializer):
    index = serializers.IntegerField(min_value=0, max_value=20)
    question = serializers.CharField(max_length=300)
    current_value = serializers.CharField(max_length=4000, required=False, allow_blank=True, default="")


class AnswerRequestSerializer(serializers.Serializer):
    questions = QuestionSerializer(many=True)
    job_title = serializers.CharField(max_length=200, required=False, allow_blank=True, default="")
    company_name = serializers.CharField(max_length=200, required=False, allow_blank=True, default="")
    job_description = serializers.CharField(max_length=6000, required=False, allow_blank=True, default="")
    job_url = serializers.CharField(max_length=500, required=False, allow_blank=True, default="")

    def validate_questions(self, value):
        if not value:
            raise serializers.ValidationError("Add at least one question.")
        if len(value) > 8:
            raise serializers.ValidationError("Ask at most 8 questions at a time.")
        indexes = [item["index"] for item in value]
        if len(indexes) != len(set(indexes)):
            raise serializers.ValidationError("Question indexes must be unique.")
        return value


class ImproveRequestSerializer(serializers.Serializer):
    kind = serializers.ChoiceField(choices=["about", "experience"])
    text = serializers.CharField(max_length=4000, required=False, allow_blank=True, default="")
    company_name = serializers.CharField(max_length=200, required=False, allow_blank=True, default="")
    job_title = serializers.CharField(max_length=200, required=False, allow_blank=True, default="")
