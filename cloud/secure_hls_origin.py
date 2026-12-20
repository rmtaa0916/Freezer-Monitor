"""Secure Render-local HLS origin adapter.

FFmpeg's HLS demuxer may fail to propagate TLS verification options from the
root playlist to nested requests. This adapter owns *every* upstream HTTPS
request with Python's verified TLS client, then serves opaque loopback-only
manifest/segment URLs in memory. It is not an external relay. It does not
own Xiaomi START/STOP and must be used inside the caller's exclusive lease.
"""
from __future__ import annotations

from collections import Counter, OrderedDict
from dataclasses import dataclass, field
import http.client
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import ipaddress
import math
import re
import secrets
import ssl
import threading
import time
from typing import Callable, Iterable, Optional
from urllib.parse import urljoin, urlsplit


class _Rejected(Exception):
    """Fixed reason only; never attach the raw upstream URL or response."""


_RANGE = re.compile(r"bytes=(?:[0-9]+-[0-9]*|-[0-9]+)\Z")
_CONTENT_RANGE = re.compile(r"bytes [0-9]+-[0-9]+/(?:[0-9]+|\*)\Z")
_URL_SCHEME = re.compile(r"[A-Za-z][A-Za-z0-9+.-]*://")

_ATTR_TAGS = frozenset({
    "#EXT-X-STREAM-INF", "#EXT-X-I-FRAME-STREAM-INF", "#EXT-X-MEDIA",
    "#EXT-X-SESSION-KEY", "#EXT-X-SESSION-DATA", "#EXT-X-KEY", "#EXT-X-MAP",
    "#EXT-X-DATERANGE", "#EXT-X-START", "#EXT-X-PART-INF", "#EXT-X-PART",
    "#EXT-X-SERVER-CONTROL", "#EXT-X-PRELOAD-HINT", "#EXT-X-RENDITION-REPORT",
    "#EXT-X-SKIP", "#EXT-X-IMAGE-STREAM-INF",
})
_SCALAR_TAGS = frozenset({
    "#EXTM3U", "#EXTINF", "#EXT-X-VERSION", "#EXT-X-TARGETDURATION",
    "#EXT-X-MEDIA-SEQUENCE", "#EXT-X-DISCONTINUITY-SEQUENCE", "#EXT-X-ENDLIST",
    "#EXT-X-PLAYLIST-TYPE", "#EXT-X-I-FRAMES-ONLY", "#EXT-X-BYTERANGE",
    "#EXT-X-DISCONTINUITY", "#EXT-X-PROGRAM-DATE-TIME", "#EXT-X-GAP",
    "#EXT-X-BITRATE", "#EXT-X-INDEPENDENT-SEGMENTS", "#EXT-X-ALLOW-CACHE",
})
_PLAYLIST_URI_TAGS = frozenset({
    "#EXT-X-MEDIA", "#EXT-X-I-FRAME-STREAM-INF", "#EXT-X-RENDITION-REPORT",
    "#EXT-X-IMAGE-STREAM-INF", "#EXT-X-STREAM-INF",
})
_KEY_URI_TAGS = frozenset({"#EXT-X-KEY", "#EXT-X-SESSION-KEY"})
_SAFE_SEGMENT_SUFFIXES = frozenset({"ts", "m4s", "mp4", "aac", "mp3", "ac3", "eac3", "vtt", "webvtt"})


@dataclass(frozen=True)
class _Entry:
    upstream: str = field(repr=False)
    kind: str
    opaque: str
    root: bool = False


def _split_attributes(body: str) -> list[str]:
    """HLS lists use quoted strings; commas within quotes are not separators."""
    pieces, start, in_quotes = [], 0, False
    for i, char in enumerate(body):
        if char == '"':
            in_quotes = not in_quotes
        elif char == "," and not in_quotes:
            pieces.append(body[start:i])
            start = i + 1
    if in_quotes:
        raise _Rejected("MALFORMED_MANIFEST_ATTRIBUTE")
    pieces.append(body[start:])
    return pieces


class _BoundedServer(ThreadingHTTPServer):
    daemon_threads = False
    block_on_close = True
    allow_reuse_address = False

    def __init__(self, addr, handler, origin, workers):
        self.origin = origin
        self.slots = threading.BoundedSemaphore(workers)
        super().__init__(addr, handler)

    def process_request(self, request, client_address):
        if not self.slots.acquire(blocking=False):
            self.origin._inc("local_busy_rejections")
            self.shutdown_request(request)
            return
        try:
            super().process_request(request, client_address)
        except BaseException:
            self.slots.release()
            raise

    def process_request_thread(self, request, client_address):
        try:
            super().process_request_thread(request, client_address)
        finally:
            self.slots.release()

    def handle_error(self, request, client_address):
        # socketserver's default prints arbitrary exceptions (could contain URLs).
        self.origin._inc("local_handler_errors")


class _Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.0"  # one request per bounded worker

    def setup(self):
        self.request.settimeout(5.0)
        super().setup()

    def log_message(self, *_args):
        pass

    def log_request(self, *_args):
        pass

    def log_error(self, *_args):
        pass

    def send_error(self, code, message=None, explain=None):
        # Base handler might echo an untrusted request target/message to body.
        self._reply(code, b"")

    def _reply(self, status, data, *, content_type=None, content_range=None):
        self.send_response_only(status)
        self.send_header("Connection", "close")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", str(len(data)))
        if content_type:
            self.send_header("Content-Type", content_type)
        if content_range:
            self.send_header("Content-Range", content_range)
        self.end_headers()
        if data:
            self.wfile.write(data)

    def do_GET(self):
        origin = self.server.origin
        origin._inc("local_requests")
        try:
            entry = origin._resolve_local(self.path)
            if entry is None:
                self._reply(404, b"")
                return
            status, data, content_type, content_range = origin._serve(entry, self.headers.get("Range"))
            self._reply(status, data, content_type=content_type, content_range=content_range)
        except (BrokenPipeError, ConnectionResetError, TimeoutError, OSError):
            origin._inc("local_response_aborted")
        except Exception:
            origin._inc("local_handler_errors")
            try:
                self._reply(502, b"")
            except OSError:
                pass


def _cache_header_parts(value, delimiter):
    start=0
    quoted=False
    escaped=False
    parts=[]
    for i,c in enumerate(value):
        if quoted:
            if escaped:
                escaped=False
            elif c=="\\":
                escaped=True
            elif c=='"':
                quoted=False
        elif c=='"':
            quoted=True
        elif c==delimiter:
            parts.append(value[start:i].strip())
            start=i+1
    return None if quoted or escaped else parts+[value[start:].strip()]


def cache_observation(age, cache_status):
    """Return only numeric Age and a coarse RFC 9211 disposition."""
    bounded_age=int(age) if isinstance(age,str) and re.fullmatch(r"[0-9]{1,10}",age) else None
    if bounded_age is not None and bounded_age>2147483648:
        bounded_age=None
    if not isinstance(cache_status,str) or not (1<=len(cache_status)<=1024) or not all(32<=ord(c)<=126 for c in cache_status):
        return bounded_age,"UNKNOWN"
    observed=set()
    for member in _cache_header_parts(cache_status,",") or ():
        parts=_cache_header_parts(member,";")
        if not parts or not parts[0]:
            continue
        hit=any(p in ("hit","hit=?1") for p in parts[1:])
        fwd=any(re.fullmatch(r"fwd=(?:bypass|method|uri-miss|vary-miss|miss|request|stale|partial)",p) for p in parts[1:])
        if not (hit and fwd):
            if hit:
                observed.add("HIT")
            if fwd:
                observed.add("FORWARDED")
    return bounded_age,("MIXED" if len(observed)>1 else next(iter(observed),"UNKNOWN"))


class SecureHLSOrigin:
    def __init__(self, source_url: str, *, allowed_hosts: Iterable[str] = (),
                 allow_host: Optional[Callable[[str], bool]] = None,
                 ssl_context: Optional[ssl.SSLContext] = None,
                 allow_local_test: bool = False, timeout: float = 8.0,
                 max_workers: int = 3, max_entries: int = 2048,
                 max_manifest_bytes: int = 1024 * 1024,
                 max_segment_bytes: int = 8 * 1024 * 1024):
        if (not math.isfinite(timeout) or timeout <= 0 or max_workers < 1
                or max_workers > 8 or max_entries < 16 or max_manifest_bytes < 128
                or max_segment_bytes < max_manifest_bytes):
            raise ValueError("INVALID_HLS_ORIGIN_LIMIT")
        self._source_url = source_url
        self._allowed_hosts = frozenset(str(host).lower().rstrip(".") for host in allowed_hosts)
        self._allow_host = allow_host
        self._ssl = ssl_context or ssl.create_default_context()
        if self._ssl.verify_mode != ssl.CERT_REQUIRED or not self._ssl.check_hostname:
            raise ValueError("INSECURE_TLS_CONTEXT")
        self._allow_local_test = allow_local_test
        self._timeout = timeout
        self._max_workers = max_workers
        self._max_entries = max_entries
        self._max_manifest_bytes = max_manifest_bytes
        self._max_segment_bytes = max_segment_bytes
        self._session = secrets.token_urlsafe(24)
        self._lock = threading.RLock()
        self._lifecycle = threading.Lock()
        self._closed = threading.Event()
        self._entries: OrderedDict[str, _Entry] = OrderedDict()
        self._by_source: dict[tuple[str, str], str] = {}
        self._stats = Counter()
        self._statuses: dict[str, Counter] = {k: Counter() for k in ("manifest", "segment", "key")}
        self._manifest_sequences: dict[str, tuple[int, int]] = {}
        self._endlist_seen = False
        self._initial_manifest_status = None
        self._initial_manifest_cache = (None,"UNKNOWN")
        self._initial_manifest_finished = False
        self._active: set[http.client.HTTPSConnection] = set()
        self._server = None
        self._server_thread = None
        self._root = None
        self.url = None
        # Validate eagerly; the caller must supply narrow provider policy.
        try:
            self._check_url(source_url)
        except _Rejected as exc:
            raise ValueError(str(exc)) from None

    def _inc(self, key, n=1):
        with self._lock:
            self._stats[key] += n

    def _check_url(self, url):
        if not isinstance(url, str) or len(url) > 16_384 or any(ord(c) <= 32 or ord(c) == 127 for c in url):
            raise _Rejected("HLS_URL_REJECTED")
        try:
            parsed = urlsplit(url)
            host = parsed.hostname
            port = parsed.port or 443
        except ValueError:
            raise _Rejected("HLS_URL_REJECTED") from None
        if parsed.scheme != "https" or not host or parsed.username or parsed.password or parsed.fragment:
            raise _Rejected("HLS_URL_REJECTED")
        host = host.lower().rstrip(".")
        if not host or (port != 443 and not self._allow_local_test):
            raise _Rejected("HLS_HOST_REJECTED")
        try:
            ipaddress.ip_address(host)
        except ValueError:
            if host == "localhost" and not self._allow_local_test:
                raise _Rejected("HLS_HOST_REJECTED")
        else:
            # Production host policy must identify explicit provider DNS names.
            if not self._allow_local_test or host not in ("127.0.0.1", "::1"):
                raise _Rejected("HLS_HOST_REJECTED")
        allowed = host in self._allowed_hosts
        if not allowed and self._allow_host:
            try:
                allowed = self._allow_host(host) is True
            except Exception:
                allowed = False
        if not allowed:
            raise _Rejected("HLS_HOST_REJECTED")
        return parsed, host, port

    def _register(self, source, kind, *, root=False) -> _Entry:
        self._check_url(source)
        key = (source, kind)
        with self._lock:
            existing = self._by_source.get(key)
            if existing:
                self._entries.move_to_end(existing)
                return self._entries[existing]
            while len(self._entries) >= self._max_entries:
                old = next((item for item in self._entries.values() if not item.root), None)
                if old is None:
                    raise _Rejected("HLS_ENTRY_LIMIT")
                self._entries.pop(old.opaque)
                self._by_source.pop((old.upstream, old.kind), None)
                self._manifest_sequences.pop(old.opaque, None)
                self._stats["entry_evictions"] += 1
            suffix = "m3u8" if kind == "manifest" else "key" if kind == "key" else "ts"
            if kind == "segment":
                extension = urlsplit(source).path.rsplit(".", 1)[-1].lower()
                if extension in _SAFE_SEGMENT_SUFFIXES:
                    suffix = extension
            opaque = secrets.token_urlsafe(18) + "." + suffix
            entry = _Entry(source, kind, opaque, root)
            self._entries[opaque] = entry
            self._by_source[key] = opaque
            return entry

    def _local_url(self, entry):
        return f"http://127.0.0.1:{self._server.server_port}/{self._session}/{entry.opaque}"

    def _resolve_local(self, path):
        # The only reachable local endpoints are bound opaque per-session paths.
        # Ignore no query strings: LL-HLS query manipulations would otherwise
        # silently alter signed URL semantics. Unsupported LL-HLS requests fail.
        if self._closed.is_set() or not isinstance(path, str) or "?" in path or "#" in path:
            self._inc("local_path_rejections")
            return None
        parts = path.split("/")
        if len(parts) != 3 or parts[0] != "" or not secrets.compare_digest(parts[1], self._session):
            self._inc("local_path_rejections")
            return None
        opaque = parts[2]
        if len(opaque) > 100:
            self._inc("local_path_rejections")
            return None
        with self._lock:
            entry = self._entries.get(opaque)
            if entry:
                self._entries.move_to_end(opaque)
                return entry
        self._inc("local_path_rejections")
        return None

    def _ref(self, base, uri, kind):
        if not uri or "{$" in uri or any(ord(c) <= 32 or ord(c) == 127 for c in uri):
            raise _Rejected("HLS_URI_REJECTED")
        resolved = urljoin(base, uri)
        return self._local_url(self._register(resolved, kind))

    def _rewrite_attributes(self, tag, body, base):
        result = []
        for piece in _split_attributes(body):
            name, sep, value = piece.partition("=")
            clean_name = name.strip().upper()
            if not sep or not re.fullmatch(r"[A-Z0-9-]+", clean_name):
                raise _Rejected("MALFORMED_MANIFEST_ATTRIBUTE")
            if clean_name == "URI" or clean_name.endswith("-URI"):
                if not (value.startswith('"') and value.endswith('"') and len(value) > 2):
                    raise _Rejected("UNSUPPORTED_URI_ATTRIBUTE")
                raw_uri = value[1:-1]
                if '"' in raw_uri:
                    raise _Rejected("MALFORMED_MANIFEST_ATTRIBUTE")
                if tag in _PLAYLIST_URI_TAGS:
                    kind = "manifest"
                elif tag in _KEY_URI_TAGS:
                    kind = "key"
                elif tag == "#EXT-X-SESSION-DATA":
                    # URL-based session data can carry further unrewritten refs.
                    raise _Rejected("UNSUPPORTED_MANIFEST_TAG")
                else:
                    kind = "segment"
                result.append(name + '="' + self._ref(base, raw_uri, kind) + '"')
            else:
                if _URL_SCHEME.search(value) or "{$" in value or "URI=" in value.upper():
                    raise _Rejected("UNHANDLED_MANIFEST_URI")
                result.append(piece)
        return ",".join(result)

    def _rewrite_manifest(self, data, entry):
        base = entry.upstream
        try:
            text = data.decode("utf-8-sig")
        except UnicodeDecodeError:
            raise _Rejected("MALFORMED_MANIFEST") from None
        if not text.startswith("#EXTM3U") or "\x00" in text or "{$" in text:
            raise _Rejected("MALFORMED_MANIFEST")
        result = []
        next_kind = "segment"
        sequence = None
        endlist = False
        for original in text.splitlines():
            line = original.strip()
            if not line:
                continue
            if not line.startswith("#"):
                result.append(self._ref(base, line, next_kind))
                next_kind = "segment"
                continue
            tag, sep, body = line.partition(":")
            if tag in _ATTR_TAGS:
                if not sep:
                    raise _Rejected("MALFORMED_MANIFEST_ATTRIBUTE")
                result.append(tag + ":" + self._rewrite_attributes(tag, body, base))
                if tag == "#EXT-X-STREAM-INF":
                    next_kind = "manifest"
            elif tag in _SCALAR_TAGS:
                if _URL_SCHEME.search(body) or "URI=" in body.upper():
                    raise _Rejected("UNHANDLED_MANIFEST_URI")
                if tag == "#EXT-X-MEDIA-SEQUENCE":
                    if sequence is not None or not body.isdecimal() or len(body) > 20:
                        raise _Rejected("MALFORMED_MEDIA_SEQUENCE")
                    sequence = int(body)
                elif tag == "#EXT-X-ENDLIST":
                    endlist = True
                result.append(line)
            elif tag.startswith("#EXT"):
                # Unknown extensions may contain an unrecognized fetchable URI.
                raise _Rejected("UNSUPPORTED_MANIFEST_TAG")
            # Plain comments are dropped instead of exposing provider metadata.
        rewritten = ("\n".join(result) + "\n").encode("utf-8")
        if len(rewritten) > self._max_manifest_bytes * 2:
            raise _Rejected("HLS_MANIFEST_SIZE_LIMIT")
        with self._lock:
            # Track actual media sequence roll per opaque internal playlist,
            # independently of rewrite/request counts. No provider URLs, paths,
            # or opaque local route tokens are exposed in summary.
            if sequence is not None:
                previous = self._manifest_sequences.get(entry.opaque)
                self._stats["media_sequence_observations"] += 1
                if previous is not None:
                    if sequence > previous[1]:
                        self._stats["media_sequence_advances"] += 1
                        self._stats["media_sequence_delta"] += sequence - previous[1]
                    elif sequence < previous[1]:
                        self._stats["media_sequence_regressions"] += 1
                if entry.opaque in self._entries:
                    self._manifest_sequences[entry.opaque] = (sequence if previous is None else previous[0], sequence)
            if endlist:
                self._endlist_seen = True
        return rewritten

    def _record_status(self, entry, status, cache=(None,"UNKNOWN")):
        with self._lock:
            self._statuses[entry.kind][str(status)] += 1
            if entry.root and not self._initial_manifest_finished:
                self._initial_manifest_status = status
                self._initial_manifest_cache = cache
                self._initial_manifest_finished = True

    def _record_failure(self, entry, code):
        with self._lock:
            self._stats[entry.kind + "_failures"] += 1
            self._stats[code] += 1
            if entry.root and not self._initial_manifest_finished:
                self._initial_manifest_finished = True

    def _serve(self, entry, range_header):
        status = None
        conn = None
        response = None
        try:
            if self._closed.is_set():
                raise _Rejected("ORIGIN_CLOSED")
            parsed, host, port = self._check_url(entry.upstream)
            # http.client never follows redirects or ambient HTTP proxy config.
            target = parsed.path or "/"
            if parsed.query or "?" in entry.upstream:
                target += "?" + parsed.query
            headers = {"Accept-Encoding": "identity", "Connection": "close"}
            if range_header and entry.kind != "manifest":
                if not _RANGE.fullmatch(range_header):
                    raise _Rejected("HLS_RANGE_REJECTED")
                headers["Range"] = range_header
            conn = http.client.HTTPSConnection(host, port, timeout=self._timeout, context=self._ssl)
            with self._lock:
                self._active.add(conn)
                self._stats["upstream_requests"] += 1
                self._stats[entry.kind + "_requests"] += 1
            deadline = time.monotonic() + self._timeout
            conn.request("GET", target, headers=headers)
            response = conn.getresponse()
            status = response.status
            cache = cache_observation(response.getheader("Age"),response.getheader("Cache-Status")) if entry.root else (None,"UNKNOWN")
            self._record_status(entry, status, cache)
            if 300 <= status < 400:
                raise _Rejected("redirect_rejections")
            if status not in (200, 206):
                self._record_failure(entry, "upstream_http_failures")
                return (status if 400 <= status < 600 else 502), b"", None, None
            if entry.kind == "manifest" and status != 200:
                raise _Rejected("HLS_PARTIAL_MANIFEST")
            if response.getheader("Content-Encoding", "identity").lower() != "identity":
                raise _Rejected("HLS_ENCODING_REJECTED")
            limit = self._max_manifest_bytes if entry.kind == "manifest" else (64 * 1024 if entry.kind == "key" else self._max_segment_bytes)
            length = response.getheader("Content-Length")
            if length is not None and (not length.isdecimal() or int(length) > limit):
                raise _Rejected("HLS_BODY_SIZE_LIMIT")
            data = bytearray()
            while True:
                left = deadline - time.monotonic()
                if left <= 0 or self._closed.is_set():
                    raise _Rejected("HLS_READ_DEADLINE")
                if conn.sock is not None:
                    conn.sock.settimeout(min(self._timeout, left))
                chunk = response.read1(min(65_536, limit + 1 - len(data)))
                if not chunk:
                    break
                data.extend(chunk)
                if len(data) > limit:
                    raise _Rejected("HLS_BODY_SIZE_LIMIT")
            content_range = None
            if status == 206:
                content_range = response.getheader("Content-Range", "")
                if not _CONTENT_RANGE.fullmatch(content_range):
                    raise _Rejected("HLS_RANGE_REJECTED")
            if entry.kind == "manifest":
                body = self._rewrite_manifest(bytes(data), entry)
                self._inc("manifest_rewrites")
                return 200, body, "application/vnd.apple.mpegurl", None
            # A mislabeled resource that actually contains another manifest is
            # rejected so the decoder cannot follow provider URLs directly.
            if data.lstrip().startswith(b"#EXTM3U") or data.startswith(b"\xef\xbb\xbf#EXTM3U"):
                raise _Rejected("UNEXPECTED_NESTED_MANIFEST")
            return status, bytes(data), "application/octet-stream", content_range
        except _Rejected as exc:
            self._record_failure(entry, str(exc))
            return 502, b"", None, None
        except ssl.SSLCertVerificationError:
            self._record_failure(entry, "tls_verification_failures")
            return 502, b"", None, None
        except (ssl.SSLError, OSError, http.client.HTTPException, UnicodeError, ValueError):
            self._record_failure(entry, "upstream_transport_failures")
            return 502, b"", None, None
        finally:
            if response is not None:
                response.close()
            if conn is not None:
                conn.close()
                with self._lock:
                    self._active.discard(conn)

    def summary(self):
        with self._lock:
            data = {key: self._stats[key] for key in (
                "upstream_requests", "manifest_requests", "segment_requests", "key_requests",
                "manifest_failures", "segment_failures", "key_failures", "redirect_rejections",
                "tls_verification_failures", "upstream_transport_failures", "upstream_http_failures",
                "local_requests", "local_busy_rejections", "local_path_rejections", "entry_evictions",
                "manifest_rewrites", "HLS_HOST_REJECTED", "HLS_URL_REJECTED",
                "media_sequence_observations", "media_sequence_advances", "media_sequence_delta",
                "media_sequence_regressions",
            )}
            data.update({
                "initial_manifest_http_status": self._initial_manifest_status,
                "initial_manifest_cache_age_s": self._initial_manifest_cache[0],
                "initial_manifest_cache_disposition": self._initial_manifest_cache[1],
                "endlist_seen": self._endlist_seen,
                "upstream_http_status_counts": {k: dict(v) for k, v in self._statuses.items()},
                "rejection_reasons": {key: value for key, value in self._stats.items()
                                      if key.isupper() and value},
            })
            return data

    def __enter__(self):
        with self._lifecycle:
            if self._server is not None or self._closed.is_set():
                raise RuntimeError("HLS_ORIGIN_SINGLE_USE")
            try:
                self._server = _BoundedServer(("127.0.0.1", 0), _Handler, self, self._max_workers)
                self._root = self._register(self._source_url, "manifest", root=True)
                self.url = self._local_url(self._root)
                self._server_thread = threading.Thread(target=self._server.serve_forever,
                                                       kwargs={"poll_interval": 0.1},
                                                       name="secure-hls-origin", daemon=True)
                self._server_thread.start()
            except BaseException:
                self._closed.set()
                if self._server is not None:
                    if self._server_thread is not None and self._server_thread.is_alive():
                        self._server.shutdown()
                        self._server_thread.join(timeout=2.0)
                    self._server.server_close()
                with self._lock:
                    self._entries.clear()
                    self._by_source.clear()
                    self._source_url = self._root = self.url = None
                raise
        return self

    def close(self):
        with self._lifecycle:
            if self._closed.is_set():
                return
            self._closed.set()
            if self._server is not None:
                if self._server_thread is not None and self._server_thread.is_alive():
                    self._server.shutdown()
                with self._lock:
                    active = list(self._active)
                for conn in active:
                    conn.close()
                self._server.server_close()
                if self._server_thread is not None and self._server_thread.is_alive():
                    self._server_thread.join(timeout=2.0)
            with self._lock:
                self._entries.clear()
                self._by_source.clear()
                self._manifest_sequences.clear()
                self._source_url = None
                self._root = None
                self.url = None

    def __exit__(self, *_exc):
        self.close()
