from pathlib import Path

from django.http import FileResponse
from rest_framework import status
from rest_framework.parsers import FormParser, MultiPartParser
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from .cache import get_cached_profile, invalidate_profile_cache, set_cached_profile
from .models import ApplicantProfile
from .serializers import ProfileUpdateSerializer
from .services import (
    RESUME_EXTENSIONS,
    RESUME_MAX_BYTES,
    get_or_create_profile,
    serialize_profile,
    update_profile,
)


def _profile_payload(user):
    cached = get_cached_profile(user.id)
    if cached is not None:
        return cached
    profile = get_or_create_profile(user)
    profile = ApplicantProfile.objects.prefetch_related("experiences", "education").get(pk=profile.pk)
    payload = serialize_profile(user, profile)
    set_cached_profile(user.id, payload)
    return payload


class ProfileView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        return Response(_profile_payload(request.user))

    def patch(self, request):
        serializer = ProfileUpdateSerializer(data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        update_profile(request.user, **serializer.validated_data)
        invalidate_profile_cache(request.user.id)
        request.user.refresh_from_db()
        return Response(_profile_payload(request.user))


class ProfileResumeView(APIView):
    permission_classes = [IsAuthenticated]
    parser_classes = [MultiPartParser, FormParser]

    def get(self, request):
        profile = get_or_create_profile(request.user)
        if not profile.resume:
            return Response({"detail": "No resume uploaded."}, status=status.HTTP_404_NOT_FOUND)
        filename = Path(profile.resume.name).name
        return FileResponse(profile.resume.open("rb"), as_attachment=True, filename=filename)

    def post(self, request):
        upload = request.FILES.get("resume")
        if upload is None:
            return Response({"resume": "Choose a resume file."}, status=status.HTTP_400_BAD_REQUEST)
        suffix = Path(upload.name).suffix.lower()
        if suffix not in RESUME_EXTENSIONS:
            return Response({"resume": "Resume must be a PDF, DOC, or DOCX file."}, status=status.HTTP_400_BAD_REQUEST)
        if upload.size > RESUME_MAX_BYTES:
            return Response({"resume": "Resume must be 5 MB or smaller."}, status=status.HTTP_400_BAD_REQUEST)

        profile = get_or_create_profile(request.user)
        if profile.resume:
            profile.resume.delete(save=False)
        profile.resume = upload
        profile.save(update_fields=["resume", "updated_at"])
        invalidate_profile_cache(request.user.id)
        return Response(_profile_payload(request.user))
