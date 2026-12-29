from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.throttling import UserRateThrottle
from rest_framework.views import APIView

from .client import AiError, AiUnavailable
from .serializers import AnswerRequestSerializer, ImproveRequestSerializer
from .services import generate_answers, improve_text


class AiRateThrottle(UserRateThrottle):
    scope = "ai"


class AnswerView(APIView):
    permission_classes = [IsAuthenticated]
    throttle_classes = [AiRateThrottle]

    def post(self, request):
        serializer = AnswerRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        try:
            answers = generate_answers(request.user, data["questions"], data)
        except AiUnavailable as exc:
            return Response({"detail": str(exc)}, status=503)
        except AiError as exc:
            return Response({"detail": str(exc)}, status=502)
        return Response({"answers": answers})


class ImproveView(APIView):
    permission_classes = [IsAuthenticated]
    throttle_classes = [AiRateThrottle]

    def post(self, request):
        serializer = ImproveRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        try:
            text = improve_text(
                request.user,
                data["kind"],
                data["text"],
                data.get("company_name") or "",
                data.get("job_title") or "",
            )
        except AiUnavailable as exc:
            return Response({"detail": str(exc)}, status=503)
        except AiError as exc:
            return Response({"detail": str(exc)}, status=502)
        return Response({"text": text})
