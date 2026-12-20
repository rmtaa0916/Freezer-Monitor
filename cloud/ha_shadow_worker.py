"""Outbound Home Assistant snapshot sender for the staging shadow endpoint."""
import argparse
import base64
import getpass
import hashlib
import json
import os
import pathlib
import re
import stat
import tempfile
import time
import urllib.error
import urllib.request
import uuid

HA_BASE = "http://127.0.0.1:8123"
HA_ENTITY = "camera.chuangmi_046a01_5391_camera_control"
STAGING_URL = "https://freezer-monitor-staging.onrender.com/v1/camera/ha-shadow-frame"
CONFIG = pathlib.Path.home() / ".config" / "freezer-monitor" / "ha-shadow.json"
LOG = pathlib.Path.home() / ".config" / "freezer-monitor" / "ha-shadow.jsonl"
MAX_JPEG = 1_000_000
INTERVAL = 300


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


OPENER = urllib.request.build_opener(urllib.request.ProxyHandler({}), NoRedirect())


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
    if not isinstance(value, dict) or set(value) != {"ha_token", "ha_shadow_token"}:
        raise ValueError("CONFIG_INVALID")
    if (not isinstance(value["ha_token"], str) or not value["ha_token"]
            or len(value["ha_token"]) > 4096 or any(c.isspace() for c in value["ha_token"])):
        raise ValueError("HA_TOKEN_INVALID")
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
    ha = getpass.getpass("Home Assistant long-lived token (hidden): ").strip()
    shadow = getpass.getpass("Render HA shadow worker token (hidden): ").strip()
    value = {"ha_token": ha, "ha_shadow_token": shadow}
    # Validate token shape locally; do not print the values.
    if not ha or len(ha) > 4096 or any(c.isspace() for c in ha):
        raise ValueError("HA_TOKEN_INVALID")
    if not re.fullmatch(r"[0-9a-f]{64}", shadow):
        raise ValueError("HA_SHADOW_TOKEN_INVALID")
    save_config(value, path)
    print("HA_SHADOW_CONFIG_SAVED mode=0600")


def fetch_jpeg(token, opener=OPENER, now=None):
    request = urllib.request.Request(
        HA_BASE + "/api/camera_proxy/" + HA_ENTITY,
        headers={"Authorization": "Bearer " + token, "Accept": "image/jpeg", "Cache-Control": "no-cache"})
    with opener.open(request, timeout=25) as response:
        body = response.read(MAX_JPEG + 1)
        mime = response.headers.get_content_type()
    if len(body) > MAX_JPEG or mime not in ("image/jpeg", "image/jpg"):
        raise ValueError("HA_SNAPSHOT_RESPONSE_INVALID")
    if not body.startswith(b"\xff\xd8") or not body.endswith(b"\xff\xd9"):
        raise ValueError("HA_SNAPSHOT_JPEG_INVALID")
    # Capture time is local receipt time. No camera timestamp is claimed.
    return int(time.time() if now is None else now), body


def submit(config, opener=OPENER, now=None):
    captured, jpeg = fetch_jpeg(config["ha_token"], opener=opener, now=now)
    fingerprint = hashlib.sha256(jpeg).hexdigest()[:16]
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
    with opener.open(req, timeout=45) as response:
        if response.status != 200:
            raise ValueError("HA_SHADOW_HTTP_REJECTED")
        result = json.loads(response.read(16_001))
    if (result.get("status") != "HA_SHADOW_FRAME_STORED" or result.get("request_id") != request_id
            or result.get("shadow_only") is not True or result.get("monitoring_enabled") is not False):
        raise ValueError("HA_SHADOW_RESPONSE_INVALID")
    print("HA_SHADOW_FRAME_STORED utc=" + str(captured) + " fingerprint=" + fingerprint, flush=True)
    append_record({"captured_at": captured, "status": "FRAME_STORED", "fingerprint": fingerprint,
        "validated": False, "alert_eligible": False})


def watch(config):
    while True:
        try:
            submit(config)
        except (OSError, ValueError, urllib.error.URLError, TimeoutError) as exc:
            label = "HTTP_" + str(exc.code) if isinstance(exc, urllib.error.HTTPError) else str(exc) if str(exc) in {
                "HA_SNAPSHOT_RESPONSE_INVALID", "HA_SNAPSHOT_JPEG_INVALID", "HA_SHADOW_RESPONSE_INVALID",
                "HA_SHADOW_HTTP_REJECTED", "CONFIG_INVALID", "HA_TOKEN_INVALID", "HA_SHADOW_TOKEN_INVALID",
                "CONFIG_DIRECTORY_PERMISSIONS_INVALID",
                "CONFIG_FILE_PERMISSIONS_INVALID", "HA_SHADOW_FRAME_STALE", "HA_SHADOW_FRAME_READ_FAILED"} else type(exc).__name__
            print("HA_SHADOW_SAMPLE_FAILED reason=" + label, flush=True)
            try:
                append_record({"observed_at": int(time.time()), "status": "FAILED", "reason": label,
                               "validated": False, "alert_eligible": False})
            except OSError:
                print("HA_SHADOW_LOG_WRITE_FAILED", flush=True)
        now = time.time()
        time.sleep(max(1, INTERVAL - (int(now) % INTERVAL)))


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
            "CONFIG_DIRECTORY_PERMISSIONS_INVALID", "CONFIG_FILE_PERMISSIONS_INVALID", "HA_TOKEN_INVALID",
            "HA_SHADOW_TOKEN_INVALID"} else type(exc).__name__
        print("HA_SHADOW_WORKER_FAILED reason=" + safe)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
