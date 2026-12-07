"""Manual private calibration capture. No permanent server storage or public image URL."""
import base64
import hashlib
from display_diagnostics import inspect_jpeg
from live_frame_check import check_frame, capture, extract_calibration_jpeg

def calibration_sample(data,key,frame_capture=capture):
    sample=None
    def probe(payload,did):
        nonlocal sample
        sample=frame_capture(payload,did,decoder=extract_calibration_jpeg)
        if not isinstance(sample,bytes) or not 4<=len(sample)<=1000000 or not sample.startswith(b"\xff\xd8") or not sample.endswith(b"\xff\xd9"):
            raise ValueError("FRAME_DECODE_FAILED")
        return {"jpeg_bytes":len(sample),"fingerprint":hashlib.sha256(sample).hexdigest()[:16]}
    result=check_frame(data,key,probe=probe)
    if result["status"]!="JPEG_DECODED":
        return result
    try:
        diagnostics=inspect_jpeg(sample)
    except Exception:
        diagnostics={"status":"DIAGNOSTICS_UNAVAILABLE","reading":None,"fresh_frame_verified":False}
    return {**result,"diagnostics":diagnostics,"status":"CALIBRATION_SAMPLE_READY",
            "image_b64":base64.b64encode(sample).decode("ascii"),
            "purpose":"manual_calibration_only"}
