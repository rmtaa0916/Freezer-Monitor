"""Fetch a fresh Xiaomi HLS frame through Home Assistant's stored session."""
import argparse
import base64
import getpass
import hashlib
import json
import os
import pathlib
import re
import shutil
import stat
import subprocess
import tempfile
import time
import urllib.error
import urllib.request
from urllib.parse import urlsplit
import uuid
import ha_capture_trace as trace
from ha_vendor_action_metadata import run_helper

HA_PROJECT = pathlib.Path("/root/projects/mi360-homeassistant")
HA_PYTHON = HA_PROJECT / "venv" / "bin" / "python"
HA_STREAM_HELPER = HA_PROJECT / "tools" / "refresh_mi360_stream.py"
HA_HLS_CONFIG = HA_PROJECT / "run" / "go2rtc-mi360.yaml"
STAGING_URL = "https://freezer-monitor-staging.onrender.com/v1/camera/ha-shadow-frame"
CONFIG = pathlib.Path.home() / ".config" / "freezer-monitor" / "ha-shadow.json"
LOG = pathlib.Path.home() / ".config" / "freezer-monitor" / "ha-shadow.jsonl"
MAX_JPEG = 1_000_000
MAX_HLS_BODY = 8_000_000
DOWNLOAD_SNAPSHOT = pathlib.Path("/mnt/sdcard/Download/coldwatch-latest.jpg")
# The Apps Script monitor also runs every five minutes. Poll often enough that
# Render's two-minute in-memory frame window contains a fresh sample when that
# trigger runs, even when Xiaomi occasionally returns an HLS 404.
INTERVAL = 60


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


OPENER = urllib.request.build_opener(urllib.request.ProxyHandler({}), NoRedirect())
HLS_OPENER = urllib.request.build_opener(urllib.request.ProxyHandler({}))


def valid_hls_url(url):
    parts = urlsplit(url) if isinstance(url, str) else None
    return bool(parts and parts.scheme == "https" and not parts.username and not parts.password
                and re.fullmatch(r"sg[0-9]+[.]livestreaming[.]io[.]mi[.]com", parts.hostname or "")
                and parts.path.startswith("/hlstranscoder/") and len(url) <= 16_384)


def private_dir(path):
    path.mkdir(mode=0o700, parents=True, exist_ok=True)
    info = path.lstat()
    if (not stat.S_ISDIR(info.st_mode) or info.st_uid != os.getuid()
            or stat.S_IMODE(info.st_mode) != 0o700):
        raise PermissionError("CONFIG_DIRECTORY_PERMISSIONS_INVALID")


def save_config(value, path=CONFIG):
    private_dir(path.parent)
    encoded = json.dumps(value, separators=(",", ":")).encode()
    fd, name = tempfile.mkstemp(prefix=".ha-shadow-", dir=path.parent)
    try:
        os.fchmod(fd, 0o600)
        with os.fdopen(fd, "wb") as stream:
            stream.write(encoded)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(name, path)
    finally:
        if os.path.exists(name):
            os.unlink(name)


def load_config(path=CONFIG):
    private_dir(path.parent)
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW)
    with os.fdopen(fd, "rb") as stream:
        info = os.fstat(stream.fileno())
        if (not stat.S_ISREG(info.st_mode) or info.st_uid != os.getuid()
                or stat.S_IMODE(info.st_mode) != 0o600):
            raise PermissionError("CONFIG_FILE_PERMISSIONS_INVALID")
        raw = stream.read(200_001)
    if len(raw) > 200_000:
        raise ValueError("CONFIG_SIZE_INVALID")
    value = json.loads(raw)
    if not isinstance(value, dict) or set(value) != {"ha_shadow_token"}:
        raise ValueError("CONFIG_INVALID")
    if not isinstance(value["ha_shadow_token"], str) or not re.fullmatch(r"[0-9a-f]{64}", value["ha_shadow_token"]):
        raise ValueError("HA_SHADOW_TOKEN_INVALID")
    return value


def append_record(record, path=LOG):
    private_dir(path.parent)
    flags = os.O_WRONLY | os.O_APPEND | os.O_CREAT | os.O_NOFOLLOW
    fd = os.open(path, flags, 0o600)
    with os.fdopen(fd, "ab") as stream:
        info = os.fstat(stream.fileno())
        if (not stat.S_ISREG(info.st_mode) or info.st_uid != os.getuid()
                or stat.S_IMODE(info.st_mode) != 0o600):
            raise PermissionError("LOG_FILE_PERMISSIONS_INVALID")
        stream.write(json.dumps(record, separators=(",", ":")).encode() + b"\n")
        stream.flush()
        os.fsync(stream.fileno())


def configure(path=CONFIG):
    if not os.isatty(0):
        raise RuntimeError("INTERACTIVE_SETUP_REQUIRED")
    shadow = getpass.getpass("Render HA shadow worker token (hidden): ").strip()
    value = {"ha_shadow_token": shadow}
    if not re.fullmatch(r"[0-9a-f]{64}", shadow):
        raise ValueError("HA_SHADOW_TOKEN_INVALID")
    save_config(value, path)
    print("HA_SHADOW_CONFIG_SAVED mode=0600")


@trace.timed("link_issue")
def fresh_hls_url(config_path=HA_HLS_CONFIG, *, project=HA_PROJECT, python=HA_PYTHON,
                  helper=HA_STREAM_HELPER, timeout=45):
    """Ask the logged-in Home Assistant Xiaomi integration for a new HLS session."""
    env = dict(os.environ)
    env["PYTHONPATH"] = str(project / "config")
    env["MI360_STREAM_MODE"] = "hls"
    try:
        result = run_helper(python, helper, project=project, env=env, timeout=timeout, trace=trace, runner=subprocess.run)
    except subprocess.TimeoutExpired:
        raise ValueError("HA_HLS_REFRESH_TIMEOUT") from None
    if result.returncode != 0:
        print("HA_HLS_REFRESH_EXIT_CODE="+str(int(result.returncode)),flush=True)
        raise ValueError("HA_HLS_REFRESH_FAILED")
    info = config_path.lstat()
    if (not stat.S_ISREG(info.st_mode) or info.st_uid != os.getuid()
            or stat.S_IMODE(info.st_mode) != 0o600):
        raise PermissionError("HA_HLS_CONFIG_PERMISSIONS_INVALID")
    raw = config_path.read_text()
    line = next((x.strip()[len("mi360:"):].strip() for x in raw.splitlines()
                 if x.strip().startswith("mi360:")), None)
    if not line:
        raise ValueError("HA_HLS_CONFIG_INVALID")
    try:
        url = json.loads(line)
    except (ValueError, TypeError):
        raise ValueError("HA_HLS_CONFIG_INVALID") from None
    if not valid_hls_url(url):
        raise ValueError("HA_HLS_URL_REJECTED")
    # The signed URL is short lived. Remove it from the helper's temporary config
    # as soon as it has been read; it is held only in memory for this capture.
    save_config({"streams": {}}, config_path)
    return url


@trace.timed("stop")
def stop_hls_stream(*, project=HA_PROJECT, python=HA_PYTHON,
                    helper=HA_STREAM_HELPER, timeout=20):
    """Close the Xiaomi HLS action session after a capture attempt."""
    env = dict(os.environ)
    env["PYTHONPATH"] = str(project / "config")
    try:
        result = run_helper(python, helper, project=project, env=env, timeout=timeout, stop=True, trace=trace, runner=subprocess.run)
    except subprocess.TimeoutExpired:
        raise ValueError("HA_HLS_STOP_FAILED") from None
    if result.returncode != 0:
        raise ValueError("HA_HLS_STOP_FAILED")


def fetch_hls_transport_stream(url, *, opener=HLS_OPENER, max_depth=5):
    """Resolve nested Xiaomi playlists and return one bounded MPEG-TS segment."""
    from urllib.parse import urljoin
    requested_kind = "initial_playlist"
    for depth in range(max_depth):
        if not valid_hls_url(url):
            raise ValueError("HA_HLS_URL_REJECTED")
        req = urllib.request.Request(url, headers={"User-Agent": "FFmpeg/7.1", "Accept": "*/*"})
        try:
            with trace.span("hls_get", depth=depth, requested_kind=requested_kind, link_age_ms=trace.link_age_ms()):
                with opener.open(req, timeout=20) as response:
                    body = response.read(MAX_HLS_BODY + 1)
                trace.note("hls_body", depth=depth, requested_kind=requested_kind,
                           http_status=getattr(response, "status", 200), bytes=len(body),
                           response_age_seconds=trace.response_age_seconds(getattr(response, "headers", None)),
                           link_age_ms=trace.link_age_ms())
        except urllib.error.HTTPError as exc:
            if exc.code == 404:
                err=ValueError("HA_HLS_UPSTREAM_404")
                err.hls_kind=requested_kind
                raise err from None
            raise ValueError("HA_HLS_HTTP_ERROR") from None
        if len(body) > MAX_HLS_BODY:
            raise ValueError("HA_HLS_BODY_TOO_LARGE")
        if body.lstrip().startswith(b"#EXTM3U"):
            text = body.decode("utf-8", "strict")
            if "#EXT-X-STREAM-INF:" in text:
                body_kind, next_kind = "master", "variant_playlist"
            elif "#EXTINF:" in text:
                body_kind, next_kind = "media", "media_segment"
            else:
                body_kind, next_kind = "playlist_unknown", "nested_unknown"
            trace.note("hls_body", depth=depth, body_kind=body_kind)
            if any(line.startswith("#EXT-X-KEY:") and "METHOD=NONE" not in line for line in text.splitlines()):
                raise ValueError("HA_HLS_ENCRYPTED_UNSUPPORTED")
            entries = [line.strip() for line in text.splitlines()
                       if line.strip() and not line.lstrip().startswith("#")]
            if not entries:
                raise ValueError("HA_HLS_PLAYLIST_EMPTY")
            url = urljoin(url, entries[-1])
            requested_kind = next_kind
            continue
        if len(body) >= 188 and len(body) % 188 == 0 and body[0] == 0x47:
            trace.note("hls_body", depth=depth, body_kind="transport_stream")
            return body
        trace.note("hls_body", depth=depth, body_kind="invalid")
        raise ValueError("HA_HLS_SEGMENT_INVALID")
    raise ValueError("HA_HLS_PLAYLIST_DEPTH_EXCEEDED")


def capture_hls_jpeg(url, *, ffmpeg=None, timeout=45, now=None):
    ffmpeg = ffmpeg or shutil.which("ffmpeg")
    if not ffmpeg:
        raise ValueError("FFMPEG_UNAVAILABLE")
    transport_stream = fetch_hls_transport_stream(url)
    try:
        try:
            with trace.span("decode"):
                result = subprocess.run(
                [ffmpeg, "-nostdin", "-hide_banner", "-loglevel", "error", "-i", "pipe:0",
                 "-frames:v", "1", "-f", "image2pipe", "-vcodec", "mjpeg", "pipe:1"],
                input=transport_stream, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                timeout=timeout, check=False)
        except subprocess.TimeoutExpired:
            raise ValueError("HA_HLS_CAPTURE_TIMEOUT") from None
        if result.returncode:
            # This decoder consumes an already downloaded MPEG-TS via pipe:0.
            # Only an actual HTTPError in fetch_hls_transport_stream is upstream.
            raise ValueError("HA_HLS_CAPTURE_FAILED")
        body = result.stdout
        if len(body) > MAX_JPEG:
            raise ValueError("HA_SNAPSHOT_RESPONSE_INVALID")
        if not body.startswith(b"\xff\xd8") or not body.endswith(b"\xff\xd9"):
            raise ValueError("HA_SNAPSHOT_JPEG_INVALID")
        trace.note("jpeg_ready", bytes=len(body), link_age_ms=trace.link_age_ms())
        return int(time.time() if now is None else now), body
    finally:
        del transport_stream


def fetch_jpeg(*, now=None, url_refresh=fresh_hls_url, capture=capture_hls_jpeg,
               pause=time.sleep, ready_delay=5, stop=None):
    """Capture after Xiaomi has had time to publish the newly started HLS session."""
    for session_attempt in range(2):
        trace.note("session", session_attempt=session_attempt+1)
        url = url_refresh()
        trace.link_issued(url=url)
        try:
            pause(ready_delay)
            for stream_attempt in range(2):
                try:
                    with trace.span("attempt", session_attempt=session_attempt+1, stream_attempt=stream_attempt+1, link_age_ms=trace.link_age_ms()):
                        return capture(url, now=now)
                except ValueError as exc:
                    if str(exc) != "HA_HLS_UPSTREAM_404":
                        raise
                    if stream_attempt:
                        break
                    pause(5)
        finally:
            if stop is not None:
                stop()
        if session_attempt:
            raise ValueError("HA_HLS_UPSTREAM_404")
    raise ValueError("HA_HLS_CAPTURE_FAILED")


def last_success_fingerprint(path=LOG):
    try:
        with path.open("r", encoding="utf-8") as stream:
            records = stream.readlines()[-100:]
    except FileNotFoundError:
        return None
    for line in reversed(records):
        try:
            record = json.loads(line)
        except (ValueError, TypeError):
            continue
        if record.get("status") == "FRAME_STORED":
            return record.get("fingerprint")
    return None


def save_latest_snapshot(jpeg, path=DOWNLOAD_SNAPSHOT):
    """Keep one successfully decoded camera frame available on the tablet."""
    if (not isinstance(jpeg, bytes) or not 4 <= len(jpeg) <= MAX_JPEG
            or not jpeg.startswith(b"\xff\xd8") or not jpeg.endswith(b"\xff\xd9")):
        raise ValueError("HA_SNAPSHOT_JPEG_INVALID")
    path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    fd, name = tempfile.mkstemp(prefix=".coldwatch-latest-", dir=str(path.parent))
    try:
        os.fchmod(fd, 0o600)
        with os.fdopen(fd, "wb") as stream:
            stream.write(jpeg)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(name, path)
    finally:
        if os.path.exists(name):
            os.unlink(name)
    return path


def inspect_reflection(jpeg):
    """Run the full-frame reflection reader locally without validating a temperature."""
    try:
        import cv2
        import numpy as np
        from reflection_shadow import inspect_full_frame
        bgr = cv2.imdecode(np.frombuffer(jpeg, dtype=np.uint8), cv2.IMREAD_COLOR)
        if bgr is None:
            raise ValueError("JPEG_DECODE_FAILED")
        rgb = cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB)
        result = inspect_full_frame(rgb)
        valid_state = {"REFLECTION_CANDIDATE": True, "REFLECTION_UNCERTAIN": False}
        if (not isinstance(result, dict) or result.get("status") not in valid_state
                or result.get("validated") is not valid_state[result["status"]]):
            raise ValueError("REFLECTION_RESULT_INVALID")
        return result
    except Exception:
        return {"status": "REFLECTION_UNAVAILABLE", "candidate": None, "validated": False}


@trace.timed("submit")
def submit(config, opener=OPENER, now=None, *, lease=None, cycle_deadline=None):
    if lease is None:
        captured, jpeg = fetch_jpeg(now=now, stop=stop_hls_stream)
    else:
        captured, jpeg = (lease.capture(now=now) if cycle_deadline is None else
                          lease.capture(now=now,cycle_deadline=cycle_deadline))
    fingerprint = hashlib.sha256(jpeg).hexdigest()[:16]
    if fingerprint == last_success_fingerprint():
        raise ValueError("HA_FRAME_UNCHANGED")
    save_latest_snapshot(jpeg)
    print("HA_DOWNLOAD_SNAPSHOT_SAVED fingerprint=" + fingerprint, flush=True)
    with trace.span("local_processing"):
        reflection = inspect_reflection(jpeg)
    record = {"captured_at": captured, "fingerprint": fingerprint,
              "reflection_status": reflection["status"],
              "reflection_candidate": reflection.get("candidate"),
              "validated": reflection.get("validated") is True, "alert_eligible": False}
    append_record({**record, "status": "FRAME_CAPTURED_LOCAL"})
    candidate = reflection.get("candidate")
    print("HA_REFLECTION_SHADOW status=" + reflection["status"] +
          " candidate=" + (str(candidate) if isinstance(candidate, int) else "NONE") +
          " validated=" + str(reflection.get("validated") is True).lower() +
          " fingerprint=" + fingerprint, flush=True)
    request_id = str(int(time.time() * 1000 if now is None else now * 1000)) + "-" + str(uuid.uuid4())
    payload = json.dumps({
        "captured_at": captured,
        "fingerprint": fingerprint,
        "image_b64": base64.b64encode(jpeg).decode("ascii"),
    }, separators=(",", ":")).encode()
    req = urllib.request.Request(STAGING_URL, data=payload, method="POST", headers={
        "Authorization": "Bearer " + config["ha_shadow_token"],
        "Content-Type": "application/json",
        "X-Freezer-Request-Id": request_id,
    })
    with trace.span("upload"):
        with opener.open(req, timeout=45) as response:
            trace.note("upload", http_status=response.status)
            if response.status != 200:
                raise ValueError("HA_SHADOW_HTTP_REJECTED")
            result = json.loads(response.read(16_001))
    server_reflection = result.get("reflection_shadow")
    reflection_validation = {"REFLECTION_CANDIDATE": True, "REFLECTION_UNCERTAIN": False,
                             "REFLECTION_UNAVAILABLE": False}
    server_reflection_ok = (isinstance(server_reflection, dict)
        and server_reflection.get("status") in reflection_validation
        and server_reflection.get("validated") is reflection_validation[server_reflection["status"]]
        and ((server_reflection.get("status") == "REFLECTION_CANDIDATE"
              and type(server_reflection.get("candidate")) is int
              and -99 <= server_reflection["candidate"] <= -1)
             or (server_reflection.get("status") != "REFLECTION_CANDIDATE"
                 and server_reflection.get("candidate") is None)))
    if (result.get("status") != "HA_SHADOW_FRAME_STORED" or result.get("request_id") != request_id
            or result.get("shadow_only") is not True or result.get("monitoring_enabled") is not True
            or result.get("advisory_monitoring_enabled") is not True
            or result.get("fresh_frame_verified") is not (server_reflection_ok and
                server_reflection.get("status") == "REFLECTION_CANDIDATE")
            or not server_reflection_ok):
        raise ValueError("HA_SHADOW_RESPONSE_INVALID")
    record["server_reflection_status"] = server_reflection["status"]
    record["server_reflection_candidate"] = server_reflection.get("candidate")
    record["validated"] = server_reflection.get("validated") is True
    print("HA_SHADOW_FRAME_STORED utc=" + str(captured) + " fingerprint=" + fingerprint, flush=True)
    append_record({**record, "status": "FRAME_STORED"})
    try:
        from ha_event_notify import notify
        with trace.span("event"):
            notify({"event_id":request_id,"captured_at":captured,"fingerprint":fingerprint})
    except Exception as exc:
        print("CW_UPLOAD_EVENT unavailable code="+type(exc).__name__,flush=True)


def watch(config):
    lease = None
    stop_requested = False
    if os.getenv("FREEZER_HLS_REUSE") == "1":
        import signal
        from ha_hls_reuse import WorkingLinkLease
        lease = WorkingLinkLease(fresh_hls_url, capture_hls_jpeg, stop_hls_stream,
                                 cold_policy=os.getenv("FREEZER_HLS_COLD_POLICY","baseline"),
                                 warm_policy=os.getenv("FREEZER_HLS_WARM_POLICY","baseline"),
                                 first_get_policy=os.getenv("FREEZER_HLS_FIRST_GET_POLICY","baseline"),
                                 cancelled=lambda:stop_requested)
        def request_shutdown(*_):
            nonlocal stop_requested
            stop_requested = True
        signal.signal(signal.SIGTERM, request_shutdown)
        signal.signal(signal.SIGINT, request_shutdown)
        print(f"HA_HLS_REUSE_ENABLED max_age_seconds={lease.max_age} max_reuses={lease.max_reuses}",flush=True)
        print(f"HA_HLS_COLD_POLICY={lease.cold_policy} max_gets={lease.cold_gets} cooldown_seconds={lease.cooldown}",flush=True)
        if lease.first_get_policy!="baseline":
            print(f"HA_HLS_FIRST_GET_POLICY={lease.first_get_policy}",flush=True)
        if lease.warm_policy!="baseline":
            print(f"HA_HLS_WARM_POLICY={lease.warm_policy} max_age_seconds={lease.max_age} max_reuses={lease.max_reuses}",flush=True)
    try:
        while not stop_requested:
            cycle_deadline=time.monotonic()+(INTERVAL-time.time()%INTERVAL)
            with trace.cycle():
                try:
                    from ha_event_notify import retry_pending
                    with trace.span("retry_pending"):
                        retry_pending()
                except Exception as exc:
                    print("CW_UPLOAD_EVENT retry_unavailable code="+type(exc).__name__,flush=True)
                try:
                    if lease is None:
                        submit(config)
                    elif lease.cold_policy=="initial404_cooldown10":
                        submit(config,lease=lease,cycle_deadline=cycle_deadline)
                    else:
                        submit(config,lease=lease)
                except (OSError, ValueError, urllib.error.URLError, TimeoutError) as exc:
                    label = "HTTP_" + str(exc.code) if isinstance(exc, urllib.error.HTTPError) else str(exc) if str(exc) in {
                        "HA_SNAPSHOT_RESPONSE_INVALID", "HA_SNAPSHOT_JPEG_INVALID", "HA_SHADOW_RESPONSE_INVALID",
                        "HA_SHADOW_HTTP_REJECTED", "CONFIG_INVALID", "HA_TOKEN_INVALID", "HA_SHADOW_TOKEN_INVALID",
                        "HA_HLS_REFRESH_TIMEOUT", "HA_HLS_REFRESH_FAILED", "HA_HLS_CONFIG_INVALID",
                        "HA_HLS_URL_REJECTED", "HA_HLS_CAPTURE_TIMEOUT", "HA_HLS_CAPTURE_FAILED",
                        "HA_HLS_UPSTREAM_404", "HA_HLS_STOP_FAILED", "HA_HLS_CONFIG_PERMISSIONS_INVALID", "FFMPEG_UNAVAILABLE",
                        "HA_FRAME_UNCHANGED", "HA_HLS_RETRY_DEFERRED", "HA_HLS_LEASE_EXPIRED", "HA_HLS_VENDOR_EXPIRY_INVALID",
                        "CONFIG_DIRECTORY_PERMISSIONS_INVALID",
                        "CONFIG_FILE_PERMISSIONS_INVALID", "HA_SHADOW_FRAME_STALE", "HA_SHADOW_FRAME_READ_FAILED"} else type(exc).__name__
                    print("HA_SHADOW_SAMPLE_FAILED reason=" + label, flush=True)
                    try:
                        append_record({"observed_at": int(time.time()), "status": "FAILED", "reason": label,
                                       "validated": False, "alert_eligible": False})
                    except OSError:
                        print("HA_SHADOW_LOG_WRITE_FAILED", flush=True)
            if stop_requested:
                break
            now = time.time()
            # Keep the normal minute boundary; graceful shutdown checks
            # between seconds while waiting, without any camera requests.
            wait_until = now + max(1, INTERVAL - (int(now) % INTERVAL))
            if lease is None:
                time.sleep(max(1, INTERVAL - (int(now) % INTERVAL)))
                continue
            while not stop_requested and time.time() < wait_until:
                if lease.warm_policy=="bounded_fifth":
                    try:
                        if lease.close_if_expired():
                            print("HA_HLS_IDLE_EXPIRY_STOP_CONFIRMED",flush=True)
                    except (OSError,ValueError):
                        # Pending ownership remains set; next scheduled cycle
                        # retries STOP before issuing any replacement START.
                        print("HA_HLS_IDLE_STOP_FAILED",flush=True)
                time.sleep(min(1,max(0,wait_until-time.time())))

    finally:
        if lease is not None:
            lease.close()
            print("HA_HLS_REUSE_STOP_CONFIRMED",flush=True)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("mode", choices=("setup", "once", "watch"))
    args = parser.parse_args()
    try:
        if args.mode == "setup":
            configure()
        else:
            config = load_config()
            if args.mode == "once":
                submit(config)
            else:
                watch(config)
    except (OSError, ValueError, RuntimeError, urllib.error.URLError) as exc:
        safe = "HTTP_" + str(exc.code) if isinstance(exc, urllib.error.HTTPError) else str(exc) if str(exc) in {"INTERACTIVE_SETUP_REQUIRED", "CONFIG_INVALID", "CONFIG_SIZE_INVALID",
            "CONFIG_DIRECTORY_PERMISSIONS_INVALID", "CONFIG_FILE_PERMISSIONS_INVALID", "HA_SHADOW_TOKEN_INVALID",
            "HA_HLS_REFRESH_TIMEOUT", "HA_HLS_REFRESH_FAILED", "HA_HLS_CONFIG_INVALID",
            "HA_HLS_CONFIG_PERMISSIONS_INVALID", "HA_HLS_URL_REJECTED", "HA_HLS_CAPTURE_TIMEOUT",
            "HA_HLS_CAPTURE_FAILED", "HA_HLS_UPSTREAM_404", "HA_HLS_STOP_FAILED",
            "FFMPEG_UNAVAILABLE", "HA_FRAME_UNCHANGED", "HA_HLS_WARM_POLICY_INVALID"} else type(exc).__name__
        print("HA_SHADOW_WORKER_FAILED reason=" + safe)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
