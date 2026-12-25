from django.core.exceptions import ValidationError as DjangoValidationError
from django_filters.rest_framework import DjangoFilterBackend
from rest_framework import filters, status, viewsets
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from .cache import get_cached_stats, set_cached_stats
from .models import JobApplication
from .pagination import JobPagination
from .serializers import ApplicationActivitySerializer, JobApplicationSerializer, NoteSerializer
from .services import add_note, create_job, dashboard_stats, delete_job, update_job


def _validation_response(exc: DjangoValidationError):
    if hasattr(exc, "message_dict"):
        return Response(exc.message_dict, status=status.HTTP_400_BAD_REQUEST)
    return Response({"detail": exc.messages}, status=status.HTTP_400_BAD_REQUEST)


class JobApplicationViewSet(viewsets.ModelViewSet):
    permission_classes = [IsAuthenticated]
    serializer_class = JobApplicationSerializer
    pagination_class = JobPagination
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_fields = ["status", "source", "location", "work_mode", "employment_type"]
    search_fields = ["company_name", "job_title", "source", "location", "job_url"]
    ordering_fields = ["created_at", "updated_at", "company_name", "job_title"]
    ordering = ["-created_at"]
    http_method_names = ["get", "post", "put", "patch", "delete", "head", "options"]

    def get_queryset(self):
        return JobApplication.objects.filter(user=self.request.user)

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            job = create_job(user=request.user, **serializer.validated_data)
        except DjangoValidationError as exc:
            return _validation_response(exc)
        return Response(self.get_serializer(job).data, status=status.HTTP_201_CREATED)

    def update(self, request, *args, **kwargs):
        partial = kwargs.pop("partial", False)
        job = self.get_object()
        serializer = self.get_serializer(job, data=request.data, partial=partial)
        serializer.is_valid(raise_exception=True)
        try:
            job = update_job(job=job, **serializer.validated_data)
        except DjangoValidationError as exc:
            return _validation_response(exc)
        return Response(self.get_serializer(job).data)

    def destroy(self, request, *args, **kwargs):
        job = self.get_object()
        delete_job(job=job)
        return Response(status=status.HTTP_204_NO_CONTENT)

    @action(detail=True, methods=["get", "post"], url_path="activities")
    def activities(self, request, pk=None):
        job = self.get_object()
        if request.method == "GET":
            queryset = job.activities.all()
            page = self.paginate_queryset(queryset)
            serializer = ApplicationActivitySerializer(page or queryset, many=True)
            if page is not None:
                return self.get_paginated_response(serializer.data)
            return Response(serializer.data)

        serializer = NoteSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        activity = add_note(job=job, description=serializer.validated_data["description"])
        return Response(ApplicationActivitySerializer(activity).data, status=status.HTTP_201_CREATED)


class DashboardStatsView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        cached = get_cached_stats(request.user.id)
        if cached is not None:
            return Response(cached)
        payload = dashboard_stats(request.user)
        set_cached_stats(request.user.id, payload)
        return Response(payload)
