"""Staging HLS continuity decoder. No camera/session lifecycle or persistence.

One instance owns one FFmpeg process. Never log the input URL, FFmpeg stderr,
or the camera JPEG bytes. The caller must enforce the upstream session lease,
provider URL allowlist, and exactly-once Xiaomi session cleanup.
"""

from __future__ import annotations

from dataclasses import dataclass, field
import math
import os
import queue
import re
import ssl
import subprocess
import threading
import time
from typing import Callable, Optional
from urllib.parse import urlsplit


# Pair the video filter's per-frame PTS with the corresponding MJPEG frame.
# Raw log lines are discarded in memory, not exposed in results or exceptions.
_SHOWINFO = re.compile(
    rb"\[Parsed_showinfo_[^\]]*\]\s+n:\s*(\d+)\s+pts:\s*\S+\s+"
    rb"pts_time:\s*([-+\d.eE]+)\b"
)
_SOI = b"\xff\xd8"
_EOI = b"\xff\xd9"
_HTTP404 = re.compile(rb"(?i)(?:\bHTTP(?:\s+error)?(?:/\d(?:\.\d)?)?\s+404\b|\bserver returned 404\b|\b404 Not Found\b)")


@dataclass(frozen=True)
class FreshFrame:
    jpeg: bytes = field(repr=False)
    pts: float
    received_at: float  # time.monotonic(), never a source/UTC timestamp
    sequence: int

    def age(self) -> float:
        return max(0.0, time.monotonic() - self.received_at)


class PersistentHLSDecoder:
    def __init__(self, *, ffmpeg: str = "ffmpeg", stale_after: float = 10.0,
                 network_timeout: float = 15.0, allow_local_test: bool = False,
                 max_frame_bytes: int = 1024 * 1024,
                 live_start_index: Optional[int] = None,
                 output_width: int = 640, sample_interval: float = 0.5,
                 ca_file: Optional[str] = None):
        if not math.isfinite(stale_after) or stale_after <= 0:
            raise ValueError("invalid stale_after")
        if not math.isfinite(network_timeout) or network_timeout <= 0:
            raise ValueError("invalid network_timeout")
        if max_frame_bytes < 1024:
            raise ValueError("invalid max_frame_bytes")
        if not isinstance(output_width, int) or output_width < 16 or output_width > 640:
            raise ValueError("invalid output_width")
        if not math.isfinite(sample_interval) or sample_interval < 0.5:
            raise ValueError("invalid sample_interval")
        self.ffmpeg = ffmpeg
        self.stale_after = stale_after
        self.network_timeout = network_timeout
        self.allow_local_test = allow_local_test
        self.max_frame_bytes = max_frame_bytes
        self.live_start_index = live_start_index
        self.output_width = output_width
        self.sample_interval = sample_interval
        self.ca_file = ca_file
        self._lock = threading.RLock()
        self._lifecycle = threading.Lock()
        self._stop = threading.Event()
        self._changed = threading.Event()
        self._pts = queue.Queue(maxsize=256)
        self._proc = None
        self._threads = []
        self._started_at = None
        self._closed_at = None
        self._first_at = None
        self._first_pts = None
        self._latest = None
        self._error = None
        self._paired = 0
        self._advanced = 0
        self._advance_wall = 0.0
        self._settled_at = None
        self._settled_pts = None
        self._max_gap = 0.0
        self._last_seq = -1
        self._http_404_before_first = 0
        self._http_404_after_first = 0

    def _fail(self, code: str) -> None:
        with self._lock:
            if not self._stop.is_set() and self._error is None:
                self._error = code
            self._changed.set()

    def _validate_url(self, url: str) -> str:
        # Provider host/path allowlisting must happen in the orchestrator.
        # Test-only HTTP is restricted to an explicitly local origin.
        try:
            parts = urlsplit(url)
            host = parts.hostname
        except ValueError:
            raise ValueError("invalid HLS source") from None
        if not host or parts.username or parts.password:
            raise ValueError("invalid HLS source")
        if parts.scheme == "https":
            return "https,tls,tcp,crypto"
        if (self.allow_local_test and parts.scheme == "http" and
                host in ("localhost", "127.0.0.1", "::1")):
            return "http,tcp,crypto"
        raise ValueError("HLS source requires HTTPS (test localhost excepted)")

    def start(self, url: str) -> "PersistentHLSDecoder":
        protocols = self._validate_url(url)
        tls_args = []
        if protocols.startswith("https"):
            trust = self.ca_file or ssl.get_default_verify_paths().cafile
            if not trust or not os.path.isfile(trust):
                raise ValueError("TLS_CA_FILE_UNAVAILABLE")
            # Fail closed if this FFmpeg build lacks TLS verification flags.
            tls_args = ["-tls_verify", "1", "-ca_file", trust]
        with self._lifecycle:
            with self._lock:
                if self._started_at is not None or self._closed_at is not None:
                    raise RuntimeError("decoder instance is single use")
                self._started_at = time.monotonic()
            cmd = [self.ffmpeg, "-nostdin", "-hide_banner", "-loglevel", "info",
                   "-filter_threads", "1", "-threads", "1",
                   "-rw_timeout", str(int(self.network_timeout * 1_000_000)),
                   "-protocol_whitelist", protocols, *tls_args]
            if self.live_start_index is not None:
                cmd += ["-live_start_index", str(self.live_start_index)]
            # Select actual input frames by source media time before encoding;
            # unlike fps's frame duplication, every output has actual source PTS.
            video_filter = (f"select=isnan(prev_selected_t)+gte(t-prev_selected_t\\,{self.sample_interval:.6f}),"
                            f"scale=w=trunc(min({self.output_width}\\,iw)/2)*2:h=-2,showinfo")
            cmd += ["-i", url, "-map", "0:v:0", "-an", "-sn", "-dn",
                    "-vf", video_filter, "-fps_mode", "passthrough", "-c:v", "mjpeg",
                    "-q:v", "5", "-threads", "1", "-f", "image2pipe", "pipe:1"]
            try:
                self._proc = subprocess.Popen(cmd, stdin=subprocess.DEVNULL,
                                              stdout=subprocess.PIPE,
                                              stderr=subprocess.PIPE, bufsize=0)
            except (OSError, ValueError):
                self._fail("DECODER_START_FAILED")
                raise RuntimeError("DECODER_START_FAILED") from None
            self._threads = [
                threading.Thread(target=self._read_pts, name="hls-pts", daemon=True),
                threading.Thread(target=self._read_frames, name="hls-jpeg", daemon=True),
            ]
            for thread in self._threads:
                thread.start()
        return self

    def _read_pts(self) -> None:
        try:
            stream = self._proc.stderr
            while not self._stop.is_set():
                line = stream.readline(16 * 1024)
                if not line:
                    break
                if _HTTP404.search(line):
                    # This counts diagnostic lines, NOT distinct HTTP requests.
                    # Never retain or emit the line or the signed URL.
                    with self._lock:
                        if self._first_at is None:
                            self._http_404_before_first += 1
                        else:
                            self._http_404_after_first += 1
                match = _SHOWINFO.search(line)
                if not match:
                    continue
                seq = int(match.group(1))
                pts = float(match.group(2))
                if not math.isfinite(pts):
                    self._fail("INVALID_MEDIA_PTS")
                    break
                try:
                    self._pts.put((seq, pts), timeout=0.5)
                except queue.Full:
                    self._fail("MEDIA_PTS_QUEUE_OVERFLOW")
                    break
        except (OSError, ValueError, OverflowError):
            self._fail("MEDIA_PTS_READ_FAILED")

    def _read_frames(self) -> None:
        data = bytearray()
        try:
            stream = self._proc.stdout
            while not self._stop.is_set():
                chunk = stream.read(64 * 1024)
                if not chunk:
                    break
                data.extend(chunk)
                while True:
                    start = data.find(_SOI)
                    if start == -1:
                        if len(data) > 1:
                            del data[:-1]
                        break
                    if start:
                        del data[:start]
                    end = data.find(_EOI, 2)
                    if end == -1:
                        if len(data) > self.max_frame_bytes:
                            self._fail("FRAME_SIZE_LIMIT")
                            return
                        break
                    length = end + len(_EOI)
                    if length > self.max_frame_bytes:
                        self._fail("FRAME_SIZE_LIMIT")
                        return
                    jpeg = bytes(data[:length])
                    del data[:length]
                    # FFmpeg showinfo is before the MJPEG encoder. One frame
                    # per PTS is required; never synthesize/reuse missing PTS.
                    try:
                        seq, pts = self._pts.get(timeout=min(2.0, self.stale_after))
                    except queue.Empty:
                        self._fail("FRAME_PTS_UNPAIRED")
                        return
                    self._record(jpeg, seq, pts, time.monotonic())
                    with self._lock:
                        if self._error is not None:
                            return
        except (OSError, ValueError):
            self._fail("DECODER_READ_FAILED")
        finally:
            with self._lock:
                if self._first_at is None and self._http_404_before_first:
                    self._fail("HTTP_404_BEFORE_FIRST_FRAME")
                elif self._first_at is not None and self._http_404_after_first:
                    self._fail("HTTP_404_AFTER_FIRST_FRAME")
                else:
                    self._fail("DECODER_EOF")

    def _record(self, jpeg: bytes, seq: int, pts: float, at: float) -> None:
        with self._lock:
            if self._error or self._stop.is_set():
                return
            if seq != self._last_seq + 1:
                self._fail("MEDIA_PTS_SEQUENCE_MISMATCH")
                return
            self._last_seq = seq
            self._paired += 1
            if self._latest is None:
                self._first_at = at
                self._first_pts = pts
            else:
                # Identical/regressing PTS cannot refresh age, even where
                # FFmpeg supplies further JPEGs or the scene appears frozen.
                if pts <= self._latest.pts:
                    return
                gap = max(0.0, at - self._latest.received_at)
                self._max_gap = max(self._max_gap, gap)
                if gap > self.stale_after:
                    self._fail("MEDIA_STALE")
                    return
                # HLS may decode the initial playlist's several buffered
                # segments almost instantaneously. Begin settled rate evidence
                # at the last frame before the first real inter-arrival pause;
                # count all wall time separately, never the startup PTS burst
                # as real-time playback duration.
                if self._settled_at is None and gap >= min(self.sample_interval / 2, 0.25):
                    self._settled_at = self._latest.received_at
                    self._settled_pts = self._latest.pts
                self._advance_wall += gap
                self._advanced += 1
            self._latest = FreshFrame(jpeg, pts, at, seq)
            self._changed.set()

    def _check_stale_locked(self, now: float) -> None:
        if (not self._stop.is_set() and self._error is None and self._latest
                and now - self._latest.received_at > self.stale_after):
            self._error = "MEDIA_STALE"
            self._changed.set()

    def latest(self, max_age: Optional[float] = None,
               *, require_live: bool = False) -> Optional[FreshFrame]:
        """Return in-memory current frame only, never a cached stale result.

        Freshness is decode-age plus forward media PTS, not camera UTC time.
        require_live also rejects startup-only buffered bursts until repeated
        forward progress accumulates several real seconds.
        """
        if max_age is not None and (not math.isfinite(max_age) or max_age < 0):
            raise ValueError("invalid max_age")
        with self._lock:
            now = time.monotonic()
            self._check_stale_locked(now)
            if self._error or self._stop.is_set() or self._latest is None:
                return None
            age_limit = self.stale_after if max_age is None else min(max_age, self.stale_after)
            if now - self._latest.received_at > age_limit:
                return None
            if require_live and not self._live_locked(minimum=5.0):
                return None
            return self._latest

    def _live_locked(self, minimum: float) -> bool:
        if self._latest is None or self._settled_at is None or self._error:
            return False
        # HLS advances in segment-sized bursts. A generous ratio tolerates
        # decode lag / initial playlist buffering but not a pure buffered burst.
        pts_span = self._latest.pts - self._settled_pts
        settled_wall = self._latest.received_at - self._settled_at
        if settled_wall < minimum or self._advanced < 2:
            return False
        ratio = pts_span / settled_wall
        return 0.60 <= ratio <= 1.60

    def wait_first(self, timeout: float) -> Optional[FreshFrame]:
        if not math.isfinite(timeout) or timeout <= 0:
            raise ValueError("invalid startup timeout")
        deadline = time.monotonic() + timeout
        while True:
            self._changed.clear()
            frame = self.latest()
            if frame:
                return frame
            with self._lock:
                if self._error or self._stop.is_set():
                    return None
            left = deadline - time.monotonic()
            if left <= 0:
                self._fail("FIRST_FRAME_TIMEOUT")
                return None
            self._changed.wait(min(left, 0.1))

    def summary(self) -> dict:
        """Only numeric state and fixed error codes, never raw input data."""
        with self._lock:
            now = self._closed_at or time.monotonic()
            self._check_stale_locked(now)
            media_span = 0.0
            age = None
            if self._latest is not None:
                media_span = max(0.0, self._latest.pts - self._first_pts)
                age = max(0.0, now - self._latest.received_at)
            settled_wall = settled_span = 0.0
            if self._latest is not None and self._settled_at is not None:
                settled_wall = max(0.0, self._latest.received_at - self._settled_at)
                settled_span = max(0.0, self._latest.pts - self._settled_pts)
            return {
                "first_frame_success": self._first_at is not None,
                "first_frame_seconds": (None if self._first_at is None else
                                        round(self._first_at - self._started_at, 3)),
                "observed_wall_seconds": (0.0 if self._started_at is None else
                                          round(now - self._started_at, 3)),
                "post_first_wall_seconds": (0.0 if self._first_at is None else
                                             round(now - self._first_at, 3)),
                "advancing_wall_seconds": round(self._advance_wall, 3),
                "media_pts_span_seconds": round(media_span, 3),
                "settled_advancing_wall_seconds": round(settled_wall, 3),
                "settled_media_pts_span_seconds": round(settled_span, 3),
                "max_advancing_gap_seconds": round(self._max_gap, 3),
                "last_frame_age_seconds": None if age is None else round(age, 3),
                "decoded_frames": self._paired,
                "advancing_frames": self._advanced,
                "http_404_diagnostic_lines_before_first_frame": self._http_404_before_first,
                "http_404_diagnostic_lines_after_first_frame": self._http_404_after_first,
                "live_confirmed": self._live_locked(minimum=5.0),
                "fresh_frame_available": (False if self._stop.is_set() else
                    self._error is None and age is not None and age <= self.stale_after),
                "reason": self._error,
                "decoder_alive": self._proc is not None and self._proc.poll() is None,
            }

    def close(self) -> None:
        with self._lifecycle:
            self._stop.set()
            self._changed.set()
            with self._lock:
                if self._closed_at is None:
                    self._closed_at = time.monotonic()
            proc = self._proc
            if proc is None:
                return
            if proc.poll() is None:
                try:
                    proc.terminate()
                except ProcessLookupError:
                    pass
                try:
                    proc.wait(timeout=2.0)
                except subprocess.TimeoutExpired:
                    try:
                        proc.kill()
                    except ProcessLookupError:
                        pass
                    proc.wait(timeout=2.0)
            for thread in self._threads:
                thread.join(timeout=2.0)
            for stream in (proc.stdout, proc.stderr):
                if stream is not None and not stream.closed:
                    stream.close()
            # No stale footage remains retained by this owner after close.
            # Keep aggregated metrics, not JPEG bytes, for final receipt.
            with self._lock:
                if self._latest is not None:
                    last = self._latest
                    self._latest = FreshFrame(b"", last.pts, last.received_at, last.sequence)

    def __enter__(self) -> "PersistentHLSDecoder":
        return self

    def __exit__(self, exc_type, exc, tb) -> None:
        self.close()


def run(url: str, *, ffmpeg: str = "ffmpeg", duration: float = 120.0,
        startup_timeout: float = 30.0, stale_after: float = 10.0,
        network_timeout: float = 15.0, allow_local_test: bool = False,
        capture_callback: Optional[Callable[[PersistentHLSDecoder], None]] = None,
        probe_interval: float = 1.0, live_start_index: Optional[int] = None,
        ca_file: Optional[str] = None, output_width: int = 640,
        sample_interval: float = 0.5) -> dict:
    """Hold one successful decoder for ``duration`` seconds after first frame.

    Probe callback receives the owner, not raw URL; caller may call latest()
    and must avoid logging or persisting footage. This routine never retries or
    issues Xiaomi START/STOP: the session orchestrator owns those operations.
    """
    if not all(math.isfinite(v) and v > 0 for v in (duration, startup_timeout, probe_interval)):
        raise ValueError("invalid continuity interval")
    decoder = PersistentHLSDecoder(ffmpeg=ffmpeg, stale_after=stale_after,
                                   network_timeout=network_timeout,
                                   allow_local_test=allow_local_test,
                                   live_start_index=live_start_index, ca_file=ca_file,
                                   output_width=output_width, sample_interval=sample_interval)
    probes = fresh = 0
    planned_probes = int(duration // probe_interval) + 1
    completion = False
    result = {}
    try:
        decoder.start(url)
        first = decoder.wait_first(startup_timeout)
        if first is not None:
            # Duration begins at actual first decode, not Xiaomi START or
            # playlist URL receipt. Round-trip startup is separately measured.
            deadline = first.received_at + duration
            next_probe = 0
            while True:
                now = time.monotonic()
                frame = decoder.latest()
                due = min(planned_probes - 1, int((now - first.received_at) / probe_interval))
                if due >= next_probe:
                    # Do not fabricate/backfill earlier slots if scheduling
                    # was delayed by a busy worker or callback.
                    probes += 1
                    if frame is not None:
                        fresh += 1
                        if capture_callback is not None:
                            capture_callback(decoder)
                    next_probe = due + 1
                if frame is None:
                    break
                if now >= deadline:
                    completion = True
                    break
                decoder._stop.wait(min(0.1, max(0.0, deadline - now)))
        result = decoder.summary()
        # A successful short test may use a shorter minimum; real continuity
        # still requires 120 seconds elapsed and progression through that span.
        adv_wall = result["settled_advancing_wall_seconds"]
        pts_span = result["settled_media_pts_span_seconds"]
        ratio = pts_span / adv_wall if adv_wall > 0 else 0.0
        result.update({
            "requested_duration_seconds": duration,
            "completed_observation_window": completion,
            "fresh_probe_slots": fresh,
            "attempted_probe_slots": probes,
            "planned_probe_slots": planned_probes,
            "missed_probe_slots": planned_probes - probes,
            "unfresh_probe_slots": probes - fresh,
            "continuity_pass": bool(completion and result["fresh_frame_available"]
                and adv_wall >= max(duration * 0.70, duration - stale_after)
                and result["advancing_frames"] >= 2 and 0.60 <= ratio <= 1.60),
        })
    except RuntimeError:
        # Avoid traceback text that could inadvertently disclose FFmpeg args;
        # only decoder launch failures should reach this block.
        if decoder.summary()["reason"] != "DECODER_START_FAILED":
            raise
        result = decoder.summary()
        result.update({"requested_duration_seconds": duration,
                       "completed_observation_window": False,
                       "fresh_probe_slots": fresh, "attempted_probe_slots": probes,
                       "planned_probe_slots": planned_probes,
                       "missed_probe_slots": planned_probes - probes,
                       "unfresh_probe_slots": probes - fresh,
                       "continuity_pass": False})
    finally:
        decoder.close()
    result["decoder_closed"] = not decoder.summary()["decoder_alive"]
    return result
