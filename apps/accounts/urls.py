from django.urls import path

from .views import (
    LoginView,
    MeView,
    OTPRequestView,
    OTPVerifyView,
    RefreshView,
    RegisterView,
    SettingsView,
)

urlpatterns = [
    path("register/", RegisterView.as_view(), name="auth-register"),
    path("login/", LoginView.as_view(), name="auth-login"),
    path("otp/request/", OTPRequestView.as_view(), name="auth-otp-request"),
    path("otp/verify/", OTPVerifyView.as_view(), name="auth-otp-verify"),
    path("token/refresh/", RefreshView.as_view(), name="token-refresh"),
    path("me/", MeView.as_view(), name="auth-me"),
    path("settings/", SettingsView.as_view(), name="auth-settings"),
]
