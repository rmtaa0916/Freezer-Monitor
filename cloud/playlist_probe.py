"""Temporary, in-memory, Xiaomi playlist availability probe. Never opens a media segment."""
import re
import threading
import urllib.error
import urllib.request
from urllib.parse import urljoin, urlsplit

MAX_MANIFEST = 262144
MAX_PROBES = 4
_lock = threading.Lock()
_used = 0


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def allowed_url(value):
    if type(value) is not str or not (1 <= len(value) <= 12000):
        return False
    if not value.isascii() or any(ord(ch) < 33 or ch in "\\\x7f" for ch in value):
        return False
    try:
        p = urlsplit(value)
        return (p.scheme == "https" and re.fullmatch(r"sg[0-9]{1,4}\.livestreaming\.io\.mi\.com", p.netloc)
                and re.fullmatch(r"/hlstranscoder/[A-Za-z0-9_./%-]+\.m3u8", p.path)
                and not p.fragment and not any(x in (".", "..") for x in p.path.split("/"))
                and not re.search(r"%(?:00|2e|2f|5c)", p.path, re.I))
    except ValueError:
        return False


def _uris(lines, marker):
    next_value = ""
    out = []
    for line in reversed(lines):
        if line.startswith(marker) and next_value:
            out.append(next_value)
        if line and not line.startswith("#"):
            next_value = line
    return list(reversed(out))


def check(url, opener=None):
    if not allowed_url(url):
        return {"status": "URL_REJECTED"}
    opener = opener or urllib.request.build_opener(urllib.request.ProxyHandler({}), _NoRedirect())
    for depth in range(3):
        stage = "ROOT" if depth == 0 else "VARIANT"
        if not allowed_url(url):
            return {"status": "URL_REJECTED", "stage": stage}
        req = urllib.request.Request(url, headers={"User-Agent": "FFmpeg/7.1",
                                                  "Accept": "application/vnd.apple.mpegurl,*/*"})
        try:
            with opener.open(req, timeout=4) as response:
                prefix = response.read(16)
                if not prefix.lstrip().startswith(b"#EXTM3U"):
                    return {"status": "NOT_PLAYLIST", "stage": stage}
                body = prefix + response.read(MAX_MANIFEST + 1 - len(prefix))
        except urllib.error.HTTPError as exc:
            exc.close()
            return {"status": "HTTP_ERROR", "stage": stage, "http": int(exc.code)}
        except (OSError, TimeoutError, ValueError):
            return {"status": "FETCH_ERROR", "stage": stage}
        if len(body) > MAX_MANIFEST:
            return {"status": "BODY_LIMIT", "stage": stage}
        lines = [line.strip() for line in body.decode("utf-8", errors="replace").splitlines()]
        count = len(set(_uris(lines, "#EXTINF:")))
        if count:
            return {"status": "MEDIA_PLAYLIST_READY", "stage": stage, "segment_count": count}
        variants = _uris(lines, "#EXT-X-STREAM-INF:")
        if not variants:
            return {"status": "NO_SEGMENTS", "stage": stage}
        try:
            url = urljoin(url, variants[-1])
        except ValueError:
            return {"status": "URL_REJECTED", "stage": "VARIANT"}
    return {"status": "NESTING_LIMIT"}


def run(data):
    global _used
    if type(data) is not dict or set(data) != {"url"} or not allowed_url(data["url"]):
        return {"status": "URL_REJECTED"}
    with _lock:
        if _used >= MAX_PROBES:
            return {"status": "PROBE_BUDGET_EXHAUSTED"}
        _used += 1
        return check(data["url"])
