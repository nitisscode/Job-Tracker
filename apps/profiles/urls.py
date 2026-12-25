from django.urls import path

from .views import ProfileResumeView, ProfileView

urlpatterns = [
    path("", ProfileView.as_view(), name="profile"),
    path("resume/", ProfileResumeView.as_view(), name="profile-resume"),
]
