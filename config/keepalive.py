from __future__ import annotations

import logging
import threading
import urllib.error
import urllib.request

from django.conf import settings

logger = logging.getLogger(__name__)

_started = False
_lock = threading.Lock()


def keepalive_url() -> str:
    explicit = getattr(settings, "KEEPALIVE_URL", "") or ""
    if explicit:
        return explicit
    host = getattr(settings, "RENDER_EXTERNAL_HOSTNAME", "") or ""
    if not host:
        return ""
    return f"https://{host}/api/ping/"


def keepalive_interval_seconds() -> int:
    return int(getattr(settings, "KEEPALIVE_INTERVAL_SECONDS", 600))


def ping_once(url: str, timeout: int = 30) -> None:
    request = urllib.request.Request(url, method="GET")
    with urllib.request.urlopen(request, timeout=timeout) as response:
        response.read()


def _loop(url: str, interval: int) -> None:
    while True:
        threading.Event().wait(interval)
        try:
            ping_once(url)
        except (urllib.error.URLError, TimeoutError, OSError):
            logger.warning("Keep-alive ping failed", exc_info=True)


def start_keepalive() -> bool:
    """Ping this service's public URL so Render's idle timer stays reset.

    Starts only from WSGI. Does nothing in development or during manage.py.
    Cannot restart an instance Render has already stopped.
    """
    global _started
    url = keepalive_url()
    interval = keepalive_interval_seconds()
    if not url or interval <= 0:
        return False
    with _lock:
        if _started:
            return False
        _started = True
    thread = threading.Thread(target=_loop, args=(url, interval), name="keepalive", daemon=True)
    thread.start()
    return True
