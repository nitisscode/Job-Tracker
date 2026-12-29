from unittest.mock import patch

from django.core.cache import cache
from django.test import SimpleTestCase, override_settings

from apps.accounts.cache import otp_rate_key, otp_request_allowed, settings_cache_key
from apps.accounts.cache.otp_rate import OTP_RATE_LIMIT
from apps.jobs.cache import get_cached_stats, invalidate_stats_cache, set_cached_stats, stats_cache_key
from apps.profiles.cache import get_cached_profile, profile_cache_key, set_cached_profile


class CacheNamespaceTests(SimpleTestCase):
    def setUp(self):
        cache.clear()

    def test_each_use_has_its_own_key_prefix(self):
        self.assertEqual(settings_cache_key("u1"), "user_settings:u1")
        self.assertEqual(stats_cache_key("u1"), "dashboard_stats:u1")
        self.assertEqual(profile_cache_key("u1"), "applicant_profile:u1")
        self.assertTrue(otp_rate_key("ada@example.com").startswith("otp_rate:"))
        self.assertNotIn("ada@example.com", otp_rate_key("ada@example.com"))

    def test_invalidating_one_use_keeps_the_others(self):
        set_cached_stats("u1", {"total": 1})
        set_cached_profile("u1", {"phone": "1"})
        invalidate_stats_cache("u1")
        self.assertIsNone(get_cached_stats("u1"))
        self.assertEqual(get_cached_profile("u1"), {"phone": "1"})

    def test_otp_requests_are_limited_per_email(self):
        for _ in range(OTP_RATE_LIMIT):
            self.assertTrue(otp_request_allowed("ada@example.com"))
        self.assertFalse(otp_request_allowed("ADA@example.com"))
        self.assertTrue(otp_request_allowed("other@example.com"))


class PingTests(SimpleTestCase):
    def test_ping_responds_without_database(self):
        response = self.client.get("/api/ping/")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {"status": "ok"})


class ObjectStorageSettingsTests(SimpleTestCase):
    def test_region_is_read_from_neon_endpoint_host(self):
        from config.settings.base import infer_s3_region

        self.assertEqual(
            infer_s3_region("https://br-x.storage.c-2.ap-southeast-1.aws.neon.tech"),
            "ap-southeast-1",
        )


class KeepAliveTests(SimpleTestCase):
    def setUp(self):
        from config import keepalive

        self.keepalive = keepalive
        self._was_started = keepalive._started
        keepalive._started = False

    def tearDown(self):
        self.keepalive._started = self._was_started

    @override_settings(KEEPALIVE_URL="", RENDER_EXTERNAL_HOSTNAME="")
    def test_no_url_without_host(self):
        self.assertEqual(self.keepalive.keepalive_url(), "")
        self.assertFalse(self.keepalive.start_keepalive())

    @override_settings(KEEPALIVE_URL="", RENDER_EXTERNAL_HOSTNAME="api.example.onrender.com")
    def test_uses_render_hostname(self):
        self.assertEqual(self.keepalive.keepalive_url(), "https://api.example.onrender.com/api/ping/")

    @override_settings(KEEPALIVE_URL="https://api.example/api/ping/")
    def test_explicit_url_wins(self):
        self.assertEqual(self.keepalive.keepalive_url(), "https://api.example/api/ping/")

    @override_settings(KEEPALIVE_URL="https://api.example/api/ping/", KEEPALIVE_INTERVAL_SECONDS=600)
    @patch("config.keepalive.threading.Thread")
    def test_starts_once_from_wsgi(self, thread_cls):
        self.assertTrue(self.keepalive.start_keepalive())
        self.assertFalse(self.keepalive.start_keepalive())
        thread_cls.assert_called_once()
        thread_cls.return_value.start.assert_called_once()
