"""Short-lived Home Assistant JPEG cache for the advisory trial path."""
import base64
import binascii
import hashlib
import threading
import time

MAX_JPEG = 1_000_000
MAX_FRAME_AGE = 120
MAX_CACHED_FRAMES = 4


def parse_shadow_frame(data, *, now=None):
    now = int(time.time()) if now is None else int(now)
    keys = {"captured_at", "fingerprint", "image_b64"}
    if not isinstance(data, dict) or set(data) != keys:
        raise ValueError("HA_SHADOW_REQUEST_INVALID")
    captured = data["captured_at"]
    if type(captured) is not int or captured > now + 10 or now - captured > MAX_FRAME_AGE:
        raise ValueError("HA_SHADOW_FRAME_STALE")
    raw = data["image_b64"]
    if not isinstance(raw, str) or not 8 <= len(raw) <= 1_333_336:
        raise ValueError("HA_SHADOW_JPEG_INVALID")
    try:
        jpeg = base64.b64decode(raw, validate=True)
    except (ValueError, binascii.Error):
        raise ValueError("HA_SHADOW_JPEG_INVALID") from None
    if (not 4 <= len(jpeg) <= MAX_JPEG or not jpeg.startswith(b"\xff\xd8")
            or not jpeg.endswith(b"\xff\xd9")):
        raise ValueError("HA_SHADOW_JPEG_INVALID")
    digest = hashlib.sha256(jpeg).hexdigest()
    if data["fingerprint"] != digest[:16]:
        raise ValueError("HA_SHADOW_FINGERPRINT_MISMATCH")
    return captured, jpeg, digest[:16]


class HomeAssistantFrameCache:
    """Hold a bounded recent JPEG window, in memory, for at most two minutes."""
    def __init__(self):
        self._lock = threading.Lock()
        self._frame = None
        self._frames = []

    def store(self, data, *, now=None):
        now = int(time.time()) if now is None else int(now)
        captured, jpeg, fingerprint = parse_shadow_frame(data, now=now)
        with self._lock:
            if self._frame and captured <= self._frame["captured_at"]:
                raise ValueError("HA_SHADOW_FRAME_NOT_ADVANCING")
            self._frame = {"captured_at": captured, "jpeg": jpeg, "fingerprint": fingerprint}
            self._frames=[f for f in self._frames if now-f["captured_at"]<=MAX_FRAME_AGE
                          and f["fingerprint"]!=fingerprint]
            self._frames.append(self._frame)
            self._frames=self._frames[-MAX_CACHED_FRAMES:]
        return {"status": "HA_SHADOW_FRAME_STORED", "captured_at": captured,
                "fingerprint": fingerprint, "monitoring_enabled": False, "shadow_only": True}

    def latest(self, *, now=None):
        now = int(time.time()) if now is None else int(now)
        with self._lock:
            frame = self._frame
            if not frame or now < frame["captured_at"] - 10 or now - frame["captured_at"] > MAX_FRAME_AGE:
                return None
            return dict(frame)

    def by_fingerprint(self, fingerprint, *, now=None):
        """Exact selection only: missing/expired requests never fall back."""
        now=int(time.time()) if now is None else int(now)
        with self._lock:
            for f in reversed(self._frames):
                if (f["fingerprint"]==fingerprint and
                        -10<=now-f["captured_at"]<=MAX_FRAME_AGE):
                    return dict(f)
        return None

    def record_reflection(self, fingerprint, reflection):
        with self._lock:
            if self._frame and self._frame["fingerprint"] == fingerprint:
                self._frame["reflection_shadow"] = dict(reflection)


def store_with_reflection(cache, data, observer=None, *, now=None):
    """Store a fresh frame and return its unvalidated full-frame shadow result."""
    result = cache.store(data, now=now)
    frame = cache.latest(now=result["captured_at"] if now is None else now)
    reflection = {"status": "REFLECTION_UNAVAILABLE", "candidate": None, "validated": False}
    try:
        if observer is None:
            from reflection_shadow import observe as observer
        if frame is not None and frame["fingerprint"] == result["fingerprint"]:
            candidate = observer(frame["jpeg"])
            try:
                from segment_shadow import submit
                submit(frame)
            except Exception:
                print("ONNX_SHADOW unavailable phase=hook", flush=True)
            expected_validation = {"REFLECTION_CANDIDATE": True, "REFLECTION_UNCERTAIN": False}
            if (isinstance(candidate, dict) and candidate.get("status") in expected_validation
                    and candidate.get("validated") is expected_validation[candidate["status"]]):
                reflection = candidate
    except Exception:
        pass
    cache.record_reflection(result["fingerprint"], reflection)
    result["reflection_shadow"] = reflection
    result["fresh_frame_verified"] = reflection.get("status") == "REFLECTION_CANDIDATE" and reflection.get("validated") is True
    result["monitoring_enabled"] = True
    result["advisory_monitoring_enabled"] = True
    return result


