from unittest.mock import patch

from django.apps import apps
from django.conf import settings
from django.test import SimpleTestCase, TestCase, override_settings
from rest_framework.test import APIClient

from apps.accounts.models import User
from apps.ai.client import AiError
from apps.profiles.models import ApplicantProfile, WorkExperience


class AiAppTests(SimpleTestCase):
    def test_ai_app_is_installed(self):
        self.assertTrue(apps.is_installed("apps.ai"))

    def test_gemini_api_key_setting_exists(self):
        self.assertTrue(hasattr(settings, "GEMINI_API_KEY"))

    def test_gemini_api_url_setting_exists(self):
        self.assertTrue(hasattr(settings, "GEMINI_API_URL"))


class AiAPITests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.user = User.objects.create_user(
            email="ada@example.com",
            password="StrongPass123!",
            first_name="Ada",
            last_name="Lovelace",
        )
        self.client.force_authenticate(self.user)
        profile = ApplicantProfile.objects.create(
            user=self.user,
            phone="9999999999",
            location="Bengaluru",
            current_title="Backend Engineer",
            about="Python developer.",
            skills=["Python", "Django"],
        )
        WorkExperience.objects.create(
            profile=profile,
            company_name="Acme",
            job_title="Engineer",
            description="Built APIs.",
        )

    def test_answers_require_authentication(self):
        self.client.force_authenticate(None)
        response = self.client.post(
            "/api/ai/answers/",
            {"questions": [{"index": 0, "question": "Why this role?"}]},
            format="json",
        )
        self.assertEqual(response.status_code, 401)

    @override_settings(GEMINI_API_KEY="", GEMINI_API_URL="https://generativelanguage.googleapis.com/v1beta")
    def test_answers_require_gemini_key(self):
        response = self.client.post(
            "/api/ai/answers/",
            {"questions": [{"index": 0, "question": "Why this role?"}]},
            format="json",
        )
        self.assertEqual(response.status_code, 503)

    @override_settings(GEMINI_API_KEY="test-key", GEMINI_API_URL="")
    def test_answers_require_gemini_url(self):
        response = self.client.post(
            "/api/ai/answers/",
            {"questions": [{"index": 0, "question": "Why this role?"}]},
            format="json",
        )
        self.assertEqual(response.status_code, 503)

    @override_settings(GEMINI_API_KEY="test-key", GEMINI_API_URL="https://generativelanguage.googleapis.com/v1beta")
    @patch("apps.ai.services.generate_text")
    def test_answers_use_profile_and_return_generated_text(self, generate_text):
        generate_text.return_value = (
            '{"answers":[{"index":0,"question":"Why this role?","answer":"I build Django APIs at Acme."}]}'
        )
        response = self.client.post(
            "/api/ai/answers/",
            {
                "questions": [{"index": 0, "question": "Why this role?"}],
                "job_title": "Backend Engineer",
                "company_name": "Globex",
            },
            format="json",
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["answers"][0]["answer"], "I build Django APIs at Acme.")
        prompt = generate_text.call_args.args[0]
        self.assertIn("Ada", prompt)
        self.assertIn("Acme", prompt)
        self.assertIn("Why this role?", prompt)
        self.assertIn("Globex", prompt)

    @override_settings(GEMINI_API_KEY="test-key", GEMINI_API_URL="https://generativelanguage.googleapis.com/v1beta")
    @patch("apps.ai.services.generate_text")
    def test_improve_returns_rewritten_text(self, generate_text):
        generate_text.return_value = '{"text":"Backend engineer focused on Django APIs."}'
        response = self.client.post(
            "/api/ai/improve/",
            {"kind": "about", "text": "Python developer."},
            format="json",
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["text"], "Backend engineer focused on Django APIs.")

    @override_settings(GEMINI_API_KEY="test-key", GEMINI_API_URL="https://generativelanguage.googleapis.com/v1beta")
    @patch("apps.ai.services.generate_text", side_effect=AiError("Gemini request failed (500)."))
    def test_gemini_failure_returns_502(self, generate_text):
        response = self.client.post(
            "/api/ai/improve/",
            {"kind": "about", "text": "Python developer."},
            format="json",
        )
        self.assertEqual(response.status_code, 502)
        self.assertEqual(response.data["detail"], "Gemini request failed (500).")

    def test_answers_reject_too_many_questions(self):
        questions = [{"index": index, "question": f"Question {index}"} for index in range(9)]
        response = self.client.post("/api/ai/answers/", {"questions": questions}, format="json")
        self.assertEqual(response.status_code, 400)
