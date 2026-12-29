from .base import *  # noqa: F403

DEBUG = env_bool("DJANGO_DEBUG", default=True)  # noqa: F405

CORS_ALLOWED_ORIGINS = env_list("CORS_ALLOWED_ORIGINS") or [  # noqa: F405
    "http://localhost:5173",
    "http://127.0.0.1:5173",
]
CORS_ALLOWED_ORIGIN_REGEXES = [
    r"^chrome-extension://[a-p]{32}$",
]
