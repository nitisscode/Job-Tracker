from .base import *  # noqa: F403

DEBUG = False
APP_ENV = "production"

env("REDIS_URL")  # noqa: F405

if RENDER_EXTERNAL_HOSTNAME:  # noqa: F405
    ALLOWED_HOSTS = [*ALLOWED_HOSTS, RENDER_EXTERNAL_HOSTNAME]  # noqa: F405
    CSRF_TRUSTED_ORIGINS = [f"https://{RENDER_EXTERNAL_HOSTNAME}"]

CORS_ALLOWED_ORIGINS = [origin.rstrip("/") for origin in env_list("CORS_ALLOWED_ORIGINS")]  # noqa: F405
CORS_ALLOWED_ORIGIN_REGEXES = [r"^chrome-extension://[a-p]{32}$"]

MIDDLEWARE = [
    MIDDLEWARE[0],  # noqa: F405
    "whitenoise.middleware.WhiteNoiseMiddleware",
    *MIDDLEWARE[1:],  # noqa: F405
]

if not AWS_REGION:  # noqa: F405
    raise RuntimeError("Missing AWS_REGION or S3_REGION")
if not AWS_ENDPOINT_URL_S3:  # noqa: F405
    raise RuntimeError("Missing AWS_ENDPOINT_URL_S3 or S3_ENDPOINT")
if not AWS_ACCESS_KEY_ID:  # noqa: F405
    raise RuntimeError("Missing AWS_ACCESS_KEY_ID or S3_ACCESS_KEY_ID")
if not AWS_SECRET_ACCESS_KEY:  # noqa: F405
    raise RuntimeError("Missing AWS_SECRET_ACCESS_KEY or S3_SECRET_ACCESS_KEY")

STORAGES = {
    "default": {"BACKEND": "apps.profiles.storage.S3Storage"},
    "staticfiles": {"BACKEND": "whitenoise.storage.CompressedManifestStaticFilesStorage"},
}

REST_FRAMEWORK = {**REST_FRAMEWORK, "NUM_PROXIES": 1}  # noqa: F405

SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
SESSION_COOKIE_SECURE = True
CSRF_COOKIE_SECURE = True
SECURE_SSL_REDIRECT = env_bool("DJANGO_SECURE_SSL_REDIRECT", default=True)  # noqa: F405
SECURE_REDIRECT_EXEMPT = [r"^api/ping/$"]
SECURE_HSTS_SECONDS = 31536000
SECURE_HSTS_INCLUDE_SUBDOMAINS = True
SECURE_HSTS_PRELOAD = True
