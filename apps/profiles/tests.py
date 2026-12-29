from datetime import date
from io import BytesIO
from unittest.mock import MagicMock, patch

from django.core.cache import cache
from django.core.files.uploadedfile import SimpleUploadedFile
from rest_framework.test import APIClient
from django.test import TestCase

from apps.accounts.models import User
from apps.profiles.cache import get_cached_profile
from apps.profiles.models import ApplicantProfile, StoredFile
from apps.profiles.services import calculate_years_of_experience
from apps.profiles.storage import DatabaseStorage, S3Storage


class ProfileAPITests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.user = User.objects.create_user(
            email="ada@example.com",
            password="StrongPass123!",
            first_name="Ada",
            last_name="Lovelace",
        )
        self.other = User.objects.create_user(email="other@example.com", password="StrongPass123!")
        self.client.force_authenticate(self.user)
        cache.clear()

    def test_profile_starts_incomplete_and_can_be_completed(self):
        response = self.client.get("/api/profile/")
        self.assertEqual(response.status_code, 200)
        self.assertFalse(response.data["is_complete"])
        self.assertIn("phone", response.data["missing_fields"])

        updated = self.client.patch(
            "/api/profile/",
            {
                "phone": "9999999999",
                "location": "Bengaluru",
                "about": "Python developer.",
                "experiences": [
                    {
                        "company_name": "Acme",
                        "job_title": "Backend Engineer",
                        "is_current": True,
                    }
                ],
            },
            format="json",
        )
        self.assertEqual(updated.status_code, 200)
        self.assertEqual(updated.data["experiences"][0]["company_name"], "Acme")
        self.assertIn("resume", updated.data["missing_fields"])

        resume = SimpleUploadedFile("ada.pdf", b"%PDF-1.4 resume", content_type="application/pdf")
        uploaded = self.client.post("/api/profile/resume/", {"resume": resume}, format="multipart")
        self.assertEqual(uploaded.status_code, 200)
        self.assertTrue(uploaded.data["is_complete"])
        self.assertEqual(uploaded.data["resume_name"], "ada.pdf")

        download = self.client.get("/api/profile/resume/")
        self.assertEqual(download.status_code, 200)

    def test_profile_is_user_scoped(self):
        self.client.patch("/api/profile/", {"phone": "111"}, format="json")
        other_client = APIClient()
        other_client.force_authenticate(self.other)
        response = other_client.get("/api/profile/")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["phone"], "")
        self.assertEqual(response.data["email"], "other@example.com")

    def test_profile_get_uses_cache_until_update(self):
        first = self.client.get("/api/profile/")
        self.assertEqual(first.status_code, 200)
        ApplicantProfile.objects.filter(user=self.user).update(phone="should-not-leak")
        cached = self.client.get("/api/profile/")
        self.assertEqual(cached.data["phone"], first.data["phone"])

        updated = self.client.patch("/api/profile/", {"phone": "222"}, format="json")
        self.assertEqual(updated.status_code, 200)
        self.assertEqual(updated.data["phone"], "222")
        fresh = self.client.get("/api/profile/")
        self.assertEqual(fresh.data["phone"], "222")

    def test_years_of_experience_are_calculated_from_dates_and_cached(self):
        response = self.client.patch(
            "/api/profile/",
            {
                "experiences": [
                    {
                        "company_name": "Acme",
                        "job_title": "Engineer",
                        "start_date": "2020-01-01",
                        "end_date": "2022-01-01",
                    },
                    {
                        "company_name": "Beta",
                        "job_title": "Senior Engineer",
                        "start_date": "2021-01-01",
                        "end_date": "2023-01-01",
                    },
                ]
            },
            format="json",
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["experiences"][0]["start_date"], "2021-01-01")
        self.assertEqual(response.data["years_of_experience"], 3)

        cached = get_cached_profile(self.user.id)
        self.assertIsNotNone(cached)
        self.assertEqual(cached["years_of_experience"], 3)
        self.assertEqual(cached["experiences"][1]["end_date"], "2022-01-01")

        fetched = self.client.get("/api/profile/")
        self.assertEqual(fetched.data["years_of_experience"], 3)

    def test_currently_working_counts_experience_until_today(self):
        response = self.client.patch(
            "/api/profile/",
            {
                "experiences": [
                    {
                        "company_name": "Acme",
                        "job_title": "Engineer",
                        "start_date": "2022-01-01",
                        "is_current": True,
                    }
                ]
            },
            format="json",
        )
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.data["experiences"][0]["is_current"])
        self.assertIsNone(response.data["experiences"][0]["end_date"])
        self.assertGreaterEqual(response.data["years_of_experience"], 4)

        cached = get_cached_profile(self.user.id)
        self.assertEqual(cached["years_of_experience"], response.data["years_of_experience"])

    def test_current_role_clears_end_date(self):
        response = self.client.patch(
            "/api/profile/",
            {
                "experiences": [
                    {
                        "company_name": "Acme",
                        "job_title": "Engineer",
                        "start_date": "2024-01-01",
                        "end_date": "2024-06-01",
                        "is_current": True,
                    }
                ]
            },
            format="json",
        )
        self.assertEqual(response.status_code, 200)
        self.assertIsNone(response.data["experiences"][0]["end_date"])
        self.assertTrue(response.data["experiences"][0]["is_current"])

    def test_end_date_cannot_be_before_start_date(self):
        response = self.client.patch(
            "/api/profile/",
            {
                "experiences": [
                    {
                        "company_name": "Acme",
                        "job_title": "Engineer",
                        "start_date": "2022-01-01",
                        "end_date": "2021-01-01",
                    }
                ]
            },
            format="json",
        )
        self.assertEqual(response.status_code, 400)

    def test_overlapping_experience_years_are_not_double_counted(self):
        years = calculate_years_of_experience(
            [
                type("Exp", (), {"start_date": date(2020, 1, 1), "end_date": date(2022, 1, 1), "is_current": False})(),
                type("Exp", (), {"start_date": date(2021, 1, 1), "end_date": date(2023, 1, 1), "is_current": False})(),
            ]
        )
        self.assertEqual(years, 3)

    def test_skills_can_be_saved_without_replacing_other_sections(self):
        self.client.patch(
            "/api/profile/",
            {
                "phone": "9999999999",
                "experiences": [{"company_name": "Acme", "job_title": "Engineer", "is_current": True}],
            },
            format="json",
        )
        response = self.client.patch(
            "/api/profile/",
            {"skills": [" Python ", "Django", "python", ""]},
            format="json",
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["skills"], ["Python", "Django"])
        self.assertEqual(response.data["phone"], "9999999999")
        self.assertEqual(response.data["experiences"][0]["company_name"], "Acme")

        cached = get_cached_profile(self.user.id)
        self.assertEqual(cached["skills"], ["Python", "Django"])

        fetched = self.client.get("/api/profile/")
        self.assertEqual(fetched.data["skills"], ["Python", "Django"])

    def test_salaries_can_be_saved_and_reject_negative_values(self):
        response = self.client.patch(
            "/api/profile/",
            {"current_salary": "1200000.00", "expected_salary": "1500000.50"},
            format="json",
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["current_salary"], "1200000.00")
        self.assertEqual(response.data["expected_salary"], "1500000.50")

        cached = get_cached_profile(self.user.id)
        self.assertEqual(cached["current_salary"], "1200000.00")
        self.assertEqual(cached["expected_salary"], "1500000.50")

        fetched = self.client.get("/api/profile/")
        self.assertEqual(fetched.data["expected_salary"], "1500000.50")

        invalid = self.client.patch("/api/profile/", {"current_salary": "-1"}, format="json")
        self.assertEqual(invalid.status_code, 400)
        self.assertIn("current_salary", invalid.data)

    def test_autofill_setting_can_be_toggled(self):
        response = self.client.patch("/api/auth/settings/", {"autofill_enabled": True}, format="json")
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.data["autofill_enabled"])


class DatabaseStorageTests(TestCase):
    def test_resume_round_trip_with_database_storage(self):
        field = ApplicantProfile._meta.get_field("resume")
        original = field.storage
        field.storage = DatabaseStorage()
        try:
            user = User.objects.create_user(email="store@example.com", password="StrongPass123!")
            client = APIClient()
            client.force_authenticate(user)
            upload = SimpleUploadedFile("cv.pdf", b"%PDF-1.4 stored", content_type="application/pdf")
            self.assertEqual(client.post("/api/profile/resume/", {"resume": upload}, format="multipart").status_code, 200)
            self.assertEqual(StoredFile.objects.count(), 1)

            download = client.get("/api/profile/resume/")
            self.assertEqual(b"".join(download.streaming_content), b"%PDF-1.4 stored")

            replacement = SimpleUploadedFile("cv.pdf", b"%PDF-1.4 new", content_type="application/pdf")
            client.post("/api/profile/resume/", {"resume": replacement}, format="multipart")
            self.assertEqual(StoredFile.objects.count(), 1)
            download = client.get("/api/profile/resume/")
            self.assertEqual(b"".join(download.streaming_content), b"%PDF-1.4 new")
        finally:
            field.storage = original


class S3StorageTests(TestCase):
    def test_resume_round_trip_and_presigned_url(self):
        objects = {}
        client = MagicMock()

        def put_object(**kwargs):
            objects[kwargs["Key"]] = kwargs["Body"]

        def get_object(**kwargs):
            return {"Body": BytesIO(objects[kwargs["Key"]])}

        def head_object(**kwargs):
            if kwargs["Key"] not in objects:
                from botocore.exceptions import ClientError

                raise ClientError({"Error": {"Code": "404"}, "ResponseMetadata": {"HTTPStatusCode": 404}}, "HeadObject")
            return {"ContentLength": len(objects[kwargs["Key"]])}

        def delete_object(**kwargs):
            objects.pop(kwargs["Key"], None)

        client.put_object.side_effect = put_object
        client.get_object.side_effect = get_object
        client.head_object.side_effect = head_object
        client.delete_object.side_effect = delete_object
        client.generate_presigned_url.return_value = "https://storage.example/assets/view"

        field = ApplicantProfile._meta.get_field("resume")
        original = field.storage
        field.storage = S3Storage(bucket="assets")
        try:
            with patch("apps.profiles.storage.s3_client", return_value=client):
                user = User.objects.create_user(email="s3@example.com", password="StrongPass123!")
                client_api = APIClient()
                client_api.force_authenticate(user)
                upload = SimpleUploadedFile("cv.pdf", b"%PDF-1.4 s3", content_type="application/pdf")
                self.assertEqual(client_api.post("/api/profile/resume/", {"resume": upload}, format="multipart").status_code, 200)
                self.assertTrue(any(key.endswith("cv.pdf") for key in objects))

                download = client_api.get("/api/profile/resume/")
                self.assertEqual(b"".join(download.streaming_content), b"%PDF-1.4 s3")

                profile = ApplicantProfile.objects.get(user=user)
                self.assertEqual(profile.resume.storage.url(profile.resume.name), "https://storage.example/assets/view")
                client.generate_presigned_url.assert_called_once()
                _, url_kwargs = client.generate_presigned_url.call_args
                self.assertEqual(client.generate_presigned_url.call_args.args[0], "get_object")
                self.assertEqual(url_kwargs["ExpiresIn"], 3600)
                self.assertEqual(url_kwargs["Params"]["Bucket"], "assets")
                self.assertEqual(client.put_object.call_args.kwargs["Bucket"], "assets")
        finally:
            field.storage = original
