"""Single-flight staging observer. Nothing is written back to the camera cache."""
from pathlib import Path
import hashlib
import os
import threading
import time

SERVICE = "srv-dcbcvkp7lnhs73ecbn80"
_lock = threading.Lock()
_last = None
_state = None


def enabled():
    return (os.getenv("RENDER_SERVICE_ID") == SERVICE
            and os.getenv("FREEZER_ONNX_SHADOW", "1") == "1")


def _decode(raw):
    import cv2
    import numpy as np
    from capture_metadata import jpeg_metadata
    meta = jpeg_metadata(raw)
    if (meta.get("width"), meta.get("height")) != (640, 360):
        raise ValueError("GEOMETRY")
    image = cv2.imdecode(np.frombuffer(raw, np.uint8), cv2.IMREAD_COLOR)
    if image is None or image.shape != (360, 640, 3):
        raise ValueError("DECODE")
    return image


def _bezel(raw):
    import numpy as np
    if hashlib.sha256(raw).hexdigest() != "04dd8293ac3844603d6981cbe6101841d8e683f2f9fb36b12f46ebcc3375395f":
        raise ValueError("REFERENCE_HASH")
    ref = np.zeros((360, 640, 3), np.uint8)
    ref[217:282, 420:505] = np.frombuffer(raw, np.uint8).reshape(65, 85, 1)
    return ref


def _load():
    from segment_reader import load_sessions
    data = (Path(__file__).parent / "segment_models" / "bezel.gray").read_bytes()
    return _bezel(data), load_sessions()


def _observe(jpeg, fingerprint):
    global _state
    start = time.monotonic()
    phase = "load"
    try:
        from segment_geometry import rectify
        from segment_reader import agree, read_panel
        if _state is None:
            _state = _load()
        reference, sessions = _state
        if jpeg is None:
            print("ONNX_SHADOW ready=1 models=2 validated=false", flush=True)
            return
        phase = "decode"
        image = _decode(jpeg)
        phase = "align"
        result = rectify(image, reference)
        panel = result[0] if isinstance(result, tuple) else result
        phase = "infer"
        votes = read_panel(panel, sessions)
        digits = agree(votes)
        status = "unaligned" if panel is None else ("candidate" if digits else "reject")
        print("ONNX_SHADOW status=%s votes=%s digits=%s fingerprint=%s ms=%d validated=false" %
              (status, "/".join(v or "?" for v in votes), digits or "?", fingerprint,
               (time.monotonic() - start) * 1000), flush=True)
    except Exception as exc:
        print("ONNX_SHADOW unavailable phase=%s code=%s" % (phase, type(exc).__name__), flush=True)
    finally:
        _lock.release()


def submit(frame=None):
    global _last
    if not enabled() or not _lock.acquire(blocking=False):
        return
    try:
        fingerprint = frame["fingerprint"] if frame else None
        if frame and fingerprint == _last:
            _lock.release()
            return
        threading.Thread(target=_observe, args=(frame["jpeg"] if frame else None, fingerprint),
                         daemon=True).start()
        _last = fingerprint
    except Exception:
        _lock.release()
        print("ONNX_SHADOW unavailable phase=submit", flush=True)
