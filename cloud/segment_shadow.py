"""Single-flight staging observer. Nothing is written back to the camera cache."""
from pathlib import Path
import hashlib
import json
import os
import re
import threading
import time

SERVICE = "srv-dcbcvkp7lnhs73ecbn80"
_lock = threading.Lock()
_last = None
_state = None


def enabled():
    service=os.getenv("RENDER_SERVICE_ID")
    allowed=(service==SERVICE or
             (service=="srv-dcl2smafngtc739tu160" and os.getenv("FREEZER_ONNX_STAGING_ENABLED")=="1"))
    return allowed and os.getenv("FREEZER_ONNX_SHADOW","1")=="1"


def geometry_diagnostics_enabled(fingerprint):
    """Development staging only. The production service cannot opt in."""
    return (os.getenv("RENDER_SERVICE_ID") == "srv-dcl2smafngtc739tu160"
            and os.getenv("FREEZER_ONNX_STAGING_ENABLED") == "1"
            and os.getenv("FREEZER_ONNX_GEOMETRY_DIAGNOSTICS") == "1"
            and isinstance(fingerprint,str)
            and re.fullmatch(r"[0-9a-f]{16}",fingerprint) is not None)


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



def choose(image, panel, sessions, *, diagnostics=None):
    from segment_reader import read_panel, agree
    from segment_reflected import reflected_votes, leading_digit_structure
    votes = read_panel(panel, sessions)
    direct = agree(votes)
    if direct is not None:
        if diagnostics is not None:
            diagnostics["reflection"] = {"reason":"DIRECT_PRIORITY"}
        return "direct", votes, direct
    if diagnostics is None:
        reflected = reflected_votes(image, sessions)
    else:
        reflected = reflected_votes(image,sessions,
                                    diagnostics=diagnostics.setdefault("reflection",{}))
    if reflected is None:
        return "direct", votes, None
    digits = agree(reflected)
    if any(v is not None and v != digits for v in votes):
        return "conflict", reflected, None
    # Preserve original model votes in diagnostics. A separate physical
    # segment check can only veto a reading; it never substitutes a digit.
    if digits and digits[0] in ("8","9"):
        structure = leading_digit_structure(image, digits[0])
        if structure != "consistent":
            return "structure_" + structure, reflected, None
    return "reflection", reflected, digits


def _observe(jpeg, fingerprint):
    global _state
    start = time.monotonic()
    phase = "load"
    try:
        from segment_geometry import rectify
        if _state is None:
            _state = _load()
        reference, sessions = _state
        if jpeg is None:
            print("ONNX_SHADOW ready=1 models=2 validated=false", flush=True)
            return
        phase = "decode"
        image = _decode(jpeg)
        phase = "align"
        diagnostics = {"direct":{}} if geometry_diagnostics_enabled(fingerprint) else None
        result = (rectify(image, reference) if diagnostics is None else
                  rectify(image,reference,diagnostics=diagnostics["direct"]))
        panel = result[0] if isinstance(result, tuple) else result
        phase = "infer"
        source, votes, digits = (choose(image,panel,sessions) if diagnostics is None else
                                 choose(image,panel,sessions,diagnostics=diagnostics))
        status = "candidate" if digits else "reject"
        if panel is None and source == "direct":
            status = "unaligned"
        print("ONNX_SHADOW status=%s source=%s votes=%s digits=%s fingerprint=%s ms=%d validated=false" %
              (status, source, "/".join(v or "?" for v in votes), digits or "?", fingerprint,
               (time.monotonic() - start) * 1000), flush=True)
        if diagnostics is not None:
            # Only our bounded, enumerated geometry metadata and validated
            # short frame fingerprint. Never log pixels, URLs or tokens.
            try:
                print("ONNX_GEOMETRY " + json.dumps(
                    {"fingerprint":fingerprint,**diagnostics},separators=(",",":"),
                    allow_nan=False),flush=True)
            except (TypeError,ValueError):
                pass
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

def advisory(frame):
    """Return a same-frame, four-vote digit hypothesis, never an alarm reading."""
    global _state
    if not enabled() or not _lock.acquire(blocking=False):
        return None
    try:
        from segment_geometry import rectify
        if _state is None:
            _state = _load()
        reference, sessions = _state
        image = _decode(frame["jpeg"])
        result = rectify(image, reference)
        panel = result[0] if isinstance(result, tuple) else result
        source, votes, digits = choose(image, panel, sessions)
        if (source not in ("direct", "reflection") or not isinstance(digits, str)
                or len(digits) != 2 or not digits.isascii() or not digits.isdigit()
                or int(digits) == 0 or list(votes) != [digits] * 4):
            return None
        return {"status": "ONNX_ADVISORY_CANDIDATE", "source": source,
                "digits": digits, "votes": list(votes), "fingerprint": frame["fingerprint"],
                "validated": False, "alert_eligible": False}
    except Exception as exc:
        print("ONNX_ADVISORY unavailable code=" + type(exc).__name__, flush=True)
        return None
    finally:
        _lock.release()
