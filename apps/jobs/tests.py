from rest_framework.test import APIClient
from django.test import TestCase

from apps.accounts.models import User
from apps.jobs.models import ApplicationActivity, JobApplication


class JobAPITests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.user = User.objects.create_user(email="owner@example.com", password="StrongPass123!")
        self.other = User.objects.create_user(email="other@example.com", password="StrongPass123!")
        self.client.force_authenticate(self.user)
        self.payload = {
            "company_name": "Acme",
            "job_title": "Backend Engineer",
            "job_url": "https://careers.acme.example/jobs/123?utm_source=linkedin",
            "location": "Remote",
            "status": "saved",
        }

    def test_create_job_from_any_portal_and_record_activity(self):
        response = self.client.post("/api/jobs/", self.payload, format="json")
        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.data["source"], "careers.acme.example")
        job = JobApplication.objects.get()
        self.assertEqual(job.user, self.user)
        self.assertEqual(job.activities.count(), 1)
        self.assertEqual(job.activities.first().activity_type, ApplicationActivity.ActivityType.CREATED)

    def test_duplicate_normalized_url_is_rejected(self):
        self.client.post("/api/jobs/", self.payload, format="json")
        duplicate = self.client.post(
            "/api/jobs/",
            {**self.payload, "job_url": "https://careers.acme.example/jobs/123"},
            format="json",
        )
        self.assertEqual(duplicate.status_code, 400)

    def test_spa_hash_job_urls_are_distinct(self):
        first = self.client.post(
            "/api/jobs/",
            {
                **self.payload,
                "job_url": "https://www1.jobdiva.com/portal/?a=portal-token#/jobs/111",
            },
            format="json",
        )
        second = self.client.post(
            "/api/jobs/",
            {
                **self.payload,
                "job_title": "Another Role",
                "job_url": "https://www1.jobdiva.com/portal/?a=portal-token#/jobs/222?jobtitle=Another",
            },
            format="json",
        )
        self.assertEqual(first.status_code, 201)
        self.assertEqual(second.status_code, 201)
        self.assertEqual(JobApplication.objects.filter(user=self.user).count(), 2)

    def test_salary_validation(self):
        response = self.client.post(
            "/api/jobs/",
            {**self.payload, "salary_min": "200", "salary_max": "100"},
            format="json",
        )
        self.assertEqual(response.status_code, 400)

    def test_user_cannot_access_another_users_job(self):
        created = self.client.post("/api/jobs/", self.payload, format="json")
        job_id = created.data["id"]
        other_client = APIClient()
        other_client.force_authenticate(self.other)
        response = other_client.get(f"/api/jobs/{job_id}/")
        self.assertEqual(response.status_code, 404)

    def test_status_change_creates_activity_and_unchanged_status_does_not(self):
        created = self.client.post("/api/jobs/", self.payload, format="json")
        job_id = created.data["id"]
        changed = self.client.patch(f"/api/jobs/{job_id}/", {"status": "applied"}, format="json")
        self.assertEqual(changed.status_code, 200)
        activities = self.client.get(f"/api/jobs/{job_id}/activities/")
        types = [item["activity_type"] for item in activities.data["results"]]
        self.assertIn("status_changed", types)

        before = ApplicationActivity.objects.filter(activity_type="status_changed").count()
        self.client.patch(f"/api/jobs/{job_id}/", {"status": "applied", "notes": "Follow up"}, format="json")
        after = ApplicationActivity.objects.filter(activity_type="status_changed").count()
        self.assertEqual(before, after)

    def test_filter_search_and_pagination(self):
        for index in range(3):
            self.client.post(
                "/api/jobs/",
                {
                    **self.payload,
                    "job_title": f"Engineer {index}",
                    "job_url": f"https://naukri.example/jobs/{index}",
                    "source": "Naukri",
                    "status": "saved" if index < 2 else "applied",
                },
                format="json",
            )
        filtered = self.client.get("/api/jobs/?status=saved&search=Engineer&page_size=1")
        self.assertEqual(filtered.status_code, 200)
        self.assertEqual(filtered.data["count"], 2)
        self.assertEqual(len(filtered.data["results"]), 1)

    def test_visited_status_is_accepted(self):
        response = self.client.post("/api/jobs/", {**self.payload, "status": "visited"}, format="json")
        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.data["status"], "visited")
        stats = self.client.get("/api/dashboard/stats/")
        self.assertEqual(stats.data["by_status"]["visited"], 1)

    def test_dashboard_stats_are_user_scoped(self):
        self.client.post("/api/jobs/", self.payload, format="json")
        JobApplication.objects.create(
            user=self.other,
            company_name="Other",
            job_title="Other Role",
            job_url="https://other.example/job",
            normalized_url="https://other.example/job",
            source="other.example",
        )
        response = self.client.get("/api/dashboard/stats/")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["total"], 1)
        self.assertEqual(response.data["by_status"]["saved"], 1)

    def test_note_can_be_added_to_activity_timeline(self):
        created = self.client.post("/api/jobs/", self.payload, format="json")
        job_id = created.data["id"]
        note = self.client.post(
            f"/api/jobs/{job_id}/activities/",
            {"description": "Recruiter replied"},
            format="json",
        )
        self.assertEqual(note.status_code, 201)
        timeline = self.client.get(f"/api/jobs/{job_id}/activities/")
        descriptions = [item["description"] for item in timeline.data["results"]]
        self.assertIn("Recruiter replied", descriptions)
