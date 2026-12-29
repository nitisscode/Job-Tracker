from django.db import connection
from django.http import JsonResponse
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny
from rest_framework.response import Response


def ping(request):
    # Keep-alive target. Skips the database and cache.
    return JsonResponse({"status": "ok"})


@api_view(["GET"])
@permission_classes([AllowAny])
def health_check(request):
    try:
        connection.ensure_connection()
    except Exception:
        return Response(
            {"status": "error", "database": "unavailable"},
            status=503,
        )
    return Response({"status": "ok", "database": "ok"})
