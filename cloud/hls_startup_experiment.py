"""Opt-in direct Xiaomi HLS startup gate. No independent camera session."""
from dataclasses import dataclass
import socket
import time
from urllib.error import HTTPError, URLError
from urllib.request import HTTPRedirectHandler, Request, build_opener

# Offsets from receipt of the provider-issued URL, not from a new START.
OFFSETS = (0, 1, 3, 6, 10)
WINDOW_SEC = 12
IO_TIMEOUT_SEC = 2
PREFIX = b"#EXTM3U"


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


@dataclass(frozen=True)
class Observation:
    status: int
    manifest: bool = False
    age: int | None = None


class ReadinessError(Exception):
    def __init__(self, reason):
        self.reason = reason
        super().__init__(reason)


def _age(headers):
    raw = headers.get("Age", "")
    return int(raw) if raw.isascii() and raw.isdecimal() and len(raw) <= 9 else None


def get_playlist_prefix(url, timeout, *, opener=None, revalidate=False):
    """One GET of the exact URL. Consume at most a manifest header and one byte."""
    if opener is None:
        opener = build_opener(NoRedirect())
    try:
        headers = {"Accept-Encoding": "identity"}
        if revalidate:
            headers["Cache-Control"] = "no-cache"
        req = Request(url, headers=headers, method="GET")
        with opener.open(req, timeout=timeout) as response:
            status = response.status
            age = _age(response.headers)
            if status != 200:
                return Observation(status, age=age)
            header = response.read(len(PREFIX) + 1)
            return Observation(status, header in (PREFIX + b"\n", PREFIX + b"\r"), age)
    except HTTPError as error:
        try:
            return Observation(error.code, age=_age(error.headers))
        finally:
            error.close()
    except (TimeoutError, socket.timeout):
        raise ReadinessError("UPSTREAM_TIMEOUT") from None
    except URLError as error:
        reason = "UPSTREAM_TIMEOUT" if isinstance(error.reason, TimeoutError) else "UPSTREAM_CONNECTION_FAILED"
        raise ReadinessError(reason) from None
    except (OSError, ValueError):
        raise ReadinessError("UPSTREAM_CONNECTION_FAILED") from None


def wait_for_playlist(url, *, probe=get_playlist_prefix, clock=time.monotonic, sleep=time.sleep, observe=lambda **_: None):
    """Allow a short readiness window only after a top-level 404."""
    start = clock()
    last = None
    for attempt, offset in enumerate(OFFSETS, 1):
        now = clock()
        if now - start >= WINDOW_SEC:
            break
        delay = start + offset - now
        if delay > 0:
            sleep(delay)
        remaining = WINDOW_SEC - (clock() - start)
        if remaining <= 0:
            break
        last = probe(url, min(remaining, IO_TIMEOUT_SEC))
        observe(attempt=attempt, http_status=last.status, elapsed_ms=round((clock()-start)*1000), age=last.age)
        if last.status == 200:
            if not last.manifest:
                raise ReadinessError("STREAM_FORMAT_INVALID")
            if clock() - start >= WINDOW_SEC:
                raise ReadinessError("UPSTREAM_TIMEOUT")
            return
        if last.status == 404:
            continue
        if last.status in (401, 403):
            raise ReadinessError("UPSTREAM_ACCESS_REJECTED")
        if last.status == 429:
            raise ReadinessError("UPSTREAM_RATE_LIMIT")
        if 300 <= last.status < 400:
            raise ReadinessError("PLAYLIST_REDIRECT_BLOCKED")
        raise ReadinessError("UPSTREAM_UNAVAILABLE")
    raise ReadinessError("UPSTREAM_NOT_FOUND" if last is not None else "UPSTREAM_TIMEOUT")
