"""Manual private calibration capture. No permanent server storage or public image URL."""
import base64
import hashlib
from display_diagnostics import inspect_jpeg, decode_gray
from panel_alignment import make_reference, reference_parts
from live_frame_check import check_frame, capture, extract_calibration_jpeg

def calibration_sample(data,key,frame_capture=capture):
    data=dict(data)
    reference=data.pop('alignment_reference',None)
    if reference is not None:
        reference_parts(reference)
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
        diagnostics=inspect_jpeg(sample,reference)
    except Exception:
        diagnostics={"status":"DIAGNOSTICS_UNAVAILABLE","reading":None,"fresh_frame_verified":False}
    return {**result,"diagnostics":diagnostics,"status":"CALIBRATION_SAMPLE_READY",
            "image_b64":base64.b64encode(sample).decode("ascii"),
            "purpose":"manual_calibration_only"}

def enroll_alignment(data):
    if not isinstance(data,dict) or set(data)!={"image_b64","fingerprint"}:
        raise ValueError("REFERENCE_REQUEST_INVALID")
    raw=data["image_b64"]
    if not isinstance(raw,str) or not 4<=len(raw)<=350000:
        raise ValueError("REFERENCE_SIZE_INVALID")
    jpeg=base64.b64decode(raw,validate=True)
    if not 4<=len(jpeg)<=262144 or not jpeg.startswith(b"\xff\xd8") or not jpeg.endswith(b"\xff\xd9"):
        raise ValueError("REFERENCE_JPEG_INVALID")
    fingerprint=hashlib.sha256(jpeg).hexdigest()[:16]
    if data["fingerprint"]!=fingerprint:
        raise ValueError("REFERENCE_HASH_MISMATCH")
    ref=make_reference(decode_gray(jpeg))
    return {"status":"ALIGNMENT_REFERENCE_READY","version":1,"reference":ref,
            "fingerprint":fingerprint,"monitoring_enabled":False}
