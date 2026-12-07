"""Manual private calibration capture. No permanent server storage or public image URL."""
import base64
import hashlib
import subprocess
import time
from monitor_readiness import freshness_candidate, session_readiness
from display_diagnostics import decode_gray, inspect_gray
from panel_alignment import make_reference, reference_parts
from live_frame_check import check_frame, capture, extract_calibration_jpeg, FrameDecodeError

def calibration_sample(data,key,frame_capture=capture,include_image=True):
    data=dict(data)
    reference=data.pop('alignment_reference',None)
    if reference is not None:
        reference_parts(reference)
    previous=data.pop('previous_clock',None)
    sample=None
    started=time.time()
    def probe(payload,did):
        nonlocal sample
        sample=frame_capture(payload,did,decoder=extract_calibration_jpeg)
        if not isinstance(sample,bytes) or not 4<=len(sample)<=1000000 or not sample.startswith(b"\xff\xd8") or not sample.endswith(b"\xff\xd9"):
            raise ValueError("FRAME_DECODE_FAILED")
        return {"jpeg_bytes":len(sample),"fingerprint":hashlib.sha256(sample).hexdigest()[:16]}
    result=check_frame(data,key,probe=probe)
    if result["status"]!="JPEG_DECODED":
        return result
    finished=time.time()
    diagnostics=diagnose(sample,reference)
    freshness=freshness_candidate(diagnostics.get("clock_candidate"),started,finished,previous)
    reply={**result,"diagnostics":diagnostics,"freshness":freshness,
           "session":session_readiness(data,key),"status":"CALIBRATION_SAMPLE_READY",
           "purpose":"manual_calibration_only"}
    if include_image:
        reply["image_b64"]=base64.b64encode(sample).decode("ascii")
    return reply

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

def capture_with_404_retry(payload,did,decoder,report,capture_fn=None,pause=None,monotonic=None):
    """Only used inside the existing check_frame lock on integrated captures."""
    capture_fn=capture if capture_fn is None else capture_fn
    pause=time.sleep if pause is None else pause
    monotonic=time.monotonic if monotonic is None else monotonic
    started=monotonic()
    report.update(attempts=1,status="FIRST_ATTEMPT_FAILED")
    try:
        sample=capture_fn(payload,did,decoder=decoder)
    except FrameDecodeError as error:
        # The first stream action already returned a provider URL. Only a
        # definite decoder 404 qualifies; never replay ambiguous cloud actions.
        if error.reason!="UPSTREAM_NOT_FOUND":
            raise
        if monotonic()-started+3>=20:
            report["status"]="RETRY_BUDGET_EXHAUSTED"
            raise
        pause(3)
        if monotonic()-started>=20:
            report["status"]="RETRY_BUDGET_EXHAUSTED"
            raise
        report.update(attempts=2,status="RETRY_FAILED")
        print("INTEGRATED_CAPTURE_RETRY_START reason=UPSTREAM_NOT_FOUND",flush=True)
        # A fresh CaptureSession revalidates device identity and obtains a
        # new provider-issued URL. Same lock, no concurrent stream, no third try.
        sample=capture_fn(payload,did,decoder=decoder)
        report["status"]="RETRY_SUCCEEDED"
        return sample
    else:
        report["status"]="FIRST_ATTEMPT_SUCCEEDED"
        return sample

def integrated_check(data,key):
    required={"revision","envelope","expected_device_id","alignment_reference","previous_clock"}
    if not isinstance(data,dict) or set(data) not in (required,required|{"include_snapshot"}):
        raise ValueError("INTEGRATED_REQUEST_INVALID")
    data=dict(data)
    include_snapshot=data.pop("include_snapshot",False)
    if type(include_snapshot) is not bool:
        raise ValueError("INTEGRATED_REQUEST_INVALID")
    reference_parts(data["alignment_reference"])
    session=session_readiness(data,key)
    if session["status"] in ("SESSION_EXPIRED","SESSION_STATUS_UNAVAILABLE"):
        return {"status":session["status"],"session":session,"revision":data["revision"],
                "monitoring_enabled":False,"fresh_frame_verified":False}
    report={"attempts":0,"status":"NOT_ATTEMPTED"}
    def retry_capture(payload,did,decoder):
        return capture_with_404_retry(payload,did,decoder,report)
    result=calibration_sample(data,key,frame_capture=retry_capture,include_image=include_snapshot)
    result["capture_retry"]=report
    if report["attempts"]==2 or report["status"]=="RETRY_BUDGET_EXHAUSTED":
        print("INTEGRATED_CAPTURE_RETRY_RESULT status="+report["status"]+
              " attempts="+str(report["attempts"]),flush=True)
    result["session"]=session_readiness(data,key)
    if result["status"]=="CALIBRATION_SAMPLE_READY":
        result["status"]="INTEGRATED_CHECK_COMPLETE"
        result["purpose"]="advisory_only"
    return result
