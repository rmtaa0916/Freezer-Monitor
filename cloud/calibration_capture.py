"""Manual private calibration capture. No permanent server storage or public image URL."""
import base64
import hashlib
import subprocess
from display_diagnostics import decode_gray, inspect_gray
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
    diagnostics=diagnose(sample,reference)
    return {**result,"diagnostics":diagnostics,"status":"CALIBRATION_SAMPLE_READY",
            "image_b64":base64.b64encode(sample).decode("ascii"),
            "purpose":"manual_calibration_only"}

def enroll_alignment(data):
    if not isinstance(data,dict) or set(data) not in ({"image_b64","fingerprint"},{"image_b64","fingerprint","alignment_reference"}):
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
    if "alignment_reference" in data:
        reference_parts(data["alignment_reference"])
        return {"status":"ALIGNMENT_SAMPLE_INSPECTED","fingerprint":fingerprint,"monitoring_enabled":False,
                "diagnostics":diagnose(jpeg,data["alignment_reference"])}
    ref=make_reference(decode_gray(jpeg))
    return {"status":"ALIGNMENT_REFERENCE_READY","version":1,"reference":ref,
            "fingerprint":fingerprint,"monitoring_enabled":False}

def diagnose(jpeg,reference):
    # Never emit raw exception messages, images, URLs or credentials in server logs.
    try:
        gray=decode_gray(jpeg)
    except subprocess.TimeoutExpired:
        reason="GRAY_DECODE_TIMEOUT"
    except ValueError:
        reason="GRAY_DECODE_REJECTED"
    except Exception:
        reason="GRAY_DECODE_ERROR"
    else:
        try:
            return inspect_gray(gray,reference)
        except Exception as e:
            # Fixed allowlist, not exception text.
            reason="ALIGNMENT_COMPUTE_ERROR"
            if isinstance(e,MemoryError):
                reason="ALIGNMENT_MEMORY_LIMIT"
            elif isinstance(e,ValueError) and str(e)=="ALIGNMENT_OUT_OF_FRAME":
                reason="ALIGNMENT_OUT_OF_FRAME"
    print("DISPLAY_DIAGNOSTICS_UNAVAILABLE "+reason,flush=True)
    return {"status":"DIAGNOSTICS_UNAVAILABLE","reason":reason,"reading":None,"fresh_frame_verified":False}
