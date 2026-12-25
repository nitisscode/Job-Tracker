from django.contrib.auth.hashers import PBKDF2PasswordHasher
from django.core import mail
from django.test import TestCase, override_settings
from rest_framework.test import APIClient

from apps.accounts.hashers import OTPHasher
from apps.accounts.models import EmailOTP, User


@override_settings(EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend")
class AuthAPITests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.password = "StrongPass123!"

    def register(self, email="ada@example.com"):
        return self.client.post(
            "/api/auth/register/",
            {"email": email, "password": self.password, "first_name": "Ada"},
            format="json",
        )

    def test_register_and_login_with_email(self):
        response = self.register()
        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.data["user"]["email"], "ada@example.com")
        self.assertIn("access", response.data["tokens"])

        login = self.client.post(
            "/api/auth/login/",
            {"email": "ada@example.com", "password": self.password},
            format="json",
        )
        self.assertEqual(login.status_code, 200)
        self.assertIn("access", login.data["tokens"])

    def test_otp_is_hashed_with_fewer_iterations_than_passwords(self):
        self.assertLess(OTPHasher.iterations, PBKDF2PasswordHasher.iterations)
        self.register()
        request = self.client.post(
            "/api/auth/otp/request/",
            {"email": "ada@example.com"},
            format="json",
        )
        self.assertEqual(request.status_code, 200)
        otp = EmailOTP.objects.get()
        self.assertTrue(otp.code_hash.startswith("pbkdf2_otp_sha256$"))
        self.assertNotIn(mail.outbox[0].body.split()[-1], otp.code_hash)

        code = mail.outbox[0].body.split("is ")[1].split(".")[0]
        verify = self.client.post(
            "/api/auth/otp/verify/",
            {"email": "ada@example.com", "code": code},
            format="json",
        )
        self.assertEqual(verify.status_code, 200)
        self.assertIn("access", verify.data["tokens"])

    def test_otp_request_does_not_reveal_missing_accounts(self):
        response = self.client.post(
            "/api/auth/otp/request/",
            {"email": "missing@example.com"},
            format="json",
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(EmailOTP.objects.count(), 0)

    def test_settings_are_private_and_updatable(self):
        tokens = self.register().data["tokens"]
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {tokens['access']}")
        response = self.client.patch(
            "/api/auth/settings/",
            {"theme": "dark", "default_page_size": 10},
            format="json",
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["theme"], "dark")
        self.assertEqual(response.data["default_page_size"], 10)

        self.client.credentials()
        denied = self.client.get("/api/auth/settings/")
        self.assertEqual(denied.status_code, 401)

    def test_password_is_hashed_with_default_hasher(self):
        self.register()
        user = User.objects.get(email="ada@example.com")
        self.assertTrue(user.password.startswith("pbkdf2_sha256$"))
        self.assertIn("$1000000$", user.password)
