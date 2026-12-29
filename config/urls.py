from django.contrib import admin
from django.urls import include, path
from drf_spectacular.views import SpectacularAPIView, SpectacularSwaggerView

from apps.jobs.views import DashboardStatsView
from config.views import health_check, ping

urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/health/", health_check, name="health-check"),
    path("api/ping/", ping, name="ping"),
    path("api/auth/", include("apps.accounts.urls")),
    path("api/dashboard/stats/", DashboardStatsView.as_view(), name="dashboard-stats"),
    path("api/jobs/", include("apps.jobs.urls")),
    path("api/profile/", include("apps.profiles.urls")),
    path("api/ai/", include("apps.ai.urls")),
    path("api/schema/", SpectacularAPIView.as_view(), name="schema"),
    path("api/docs/", SpectacularSwaggerView.as_view(url_name="schema"), name="swagger-ui"),
]
