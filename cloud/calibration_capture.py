"""Manual private calibration capture. No permanent server storage or public image URL."""
import base64
import hashlib
import os
import re
import subprocess
import time
from monitor_readiness import freshness_candidate, session_readiness
from display_diagnostics import decode_gray, inspect_gray
from capture_metadata import jpeg_metadata
from alignment_telemetry import alignment_summary
from panel_alignment import make_reference, reference_parts
from live_frame_check import check_frame, capture, extract_calibration_jpeg, extract_calibration_frames, FrameDecodeError

def select_frame(frames,reference,started,finished,previous):
    """Select only existing qualified candidates; conflicting candidates are uncertain."""
    evaluated=[]
    seen=set()
    for frame in frames:
        fp=hashlib.sha256(frame).hexdigest()[:16]
        if fp in seen:
            continue
        seen.add(fp)
        diag=diagnose(frame,reference)
        fresh=freshness_candidate(diag.get("clock_candidate"),started,finished,previous)
        q=diag.get("recognition",{})
        candidate=q.get("candidate")
        qualified=(diag.get("alignment",{}).get("status")=="ALIGNMENT_OK"
                   and fresh["status"]=="CLOCK_AGE_CANDIDATE_OK"
                   and q.get("status")=="ADVISORY_CANDIDATE" and q.get("validated") is False
                   and type(candidate) is int and 0<=candidate<=99)
        evaluated.append((frame,diag,fresh,qualified,candidate))
    good=[x for x in evaluated if x[3]]
    conflict=len({x[4] for x in good})>1
    pool=good or [x for x in evaluated if x[2]["status"]=="CLOCK_AGE_CANDIDATE_OK"] or evaluated
    frame,diag,fresh,_,_=max(pool,key=lambda x:x[1].get("clock_candidate") or "")
    # Log bounded diagnostics from each distinct frame already captured.
    # Do not alter selection, freshness, recognition, or camera requests.
    for index,(observed,observed_diag,observed_fresh,qualified,_) in enumerate(evaluated,1):
        geometry=alignment_summary(observed_diag)
        metadata=jpeg_metadata(observed)
        width=metadata.get("width",0); height=metadata.get("height",0)
        fresh_status=observed_fresh.get("status")
        if fresh_status not in ("CLOCK_AGE_CANDIDATE_OK","CLOCK_UNREADABLE_OR_INVALID","CLOCK_IN_FUTURE","CLOCK_STALE","CLOCK_NOT_ADVANCING","SAVED_SAMPLE_ONLY"):
            fresh_status="UNKNOWN"
        print("CAPTURE_SEQUENCE_FRAME index="+str(index)+" selected="+str(int(observed is frame))+
              " qualified="+str(int(qualified))+" width="+str(width)+" height="+str(height)+
              " freshness="+fresh_status+" "+(geometry or "CAPTURE_ALIGNMENT_UNAVAILABLE"),flush=True)

    # Observe existing distinct frames; do not change selection or acceptance.
    try:
        from refresh_phase_shadow import log_observation
        log_observation(evaluated)
    except Exception:
        pass
    if conflict:
        diag=dict(diag,recognition=dict(diag["recognition"],status="DIGIT_PAIR_UNCERTAIN",candidate=None))
    diag=dict(diag,frame_selection={"distinct_frames":len(evaluated),"qualified_frames":len(good),
                                   "conflict":conflict})
    return frame,diag,fresh

def calibration_sample(data,key,frame_capture=capture,include_image=True,multi_frame=False):
    data=dict(data)
    reference=data.pop('alignment_reference',None)
    if reference is not None:
        reference_parts(reference)
    previous=data.pop('previous_clock',None)
    frames=None
    started=time.time()
    def probe(payload,did):
        nonlocal frames
        samples=frame_capture(payload,did,decoder=extract_calibration_frames if multi_frame else extract_calibration_jpeg)
        frames=(samples,) if isinstance(samples,bytes) else samples
        if not isinstance(frames,tuple) or not 1<=len(frames)<=3 or any(
            not isinstance(sample,bytes) or not 4<=len(sample)<=1000000 or not sample.startswith(b"\xff\xd8") or not sample.endswith(b"\xff\xd9") for sample in frames):
            raise ValueError("FRAME_DECODE_FAILED")
        sample=frames[0]
        return {"jpeg_bytes":len(sample),"fingerprint":hashlib.sha256(sample).hexdigest()[:16]}
    result=check_frame(data,key,probe=probe)
    if result["status"]!="JPEG_DECODED":
        return result
    finished=time.time()
    if multi_frame:
        sample,diagnostics,freshness=select_frame(frames,reference,started,finished,previous)
    else:
        sample=frames[0]
        diagnostics=diagnose(sample,reference)
        freshness=freshness_candidate(diagnostics.get("clock_candidate"),started,finished,previous)
    reply={**result,"jpeg_bytes":len(sample),"fingerprint":hashlib.sha256(sample).hexdigest()[:16],
           "diagnostics":diagnostics,"freshness":freshness,
           "session":session_readiness(data,key),"status":"CALIBRATION_SAMPLE_READY",
           "purpose":"manual_calibration_only"}
    # Diagnostic-only recovery search; selected capture and reply are unchanged.
    if multi_frame and freshness.get("status")=="CLOCK_AGE_CANDIDATE_OK":
        try:
            from adaptive_live_shadow import observe as observe_adaptive
            if not observe_adaptive(sample,diagnostics):
                from profile_v2_live_shadow import observe as observe_profile
                if not observe_profile(sample,diagnostics):
                    from recovery_shadow import observe
                    observe(sample,diagnostics,reference)
        except Exception:
            print("CAPTURE_SHADOW_GEOMETRY_UNAVAILABLE",flush=True)
    if (multi_frame and freshness.get("status")=="CLOCK_AGE_CANDIDATE_OK"
            and diagnostics.get("recognition",{}).get("status")!="ADVISORY_CANDIDATE"):
        try:
            from reflection_shadow import observe as observe_reflection
            observe_reflection(sample)
        except Exception:
            print("CAPTURE_REFLECTION_SHADOW_UNAVAILABLE",flush=True)
    metadata=jpeg_metadata(sample)
    if metadata["status"]=="JPEG_DIMENSIONS_OBSERVED":
        print("CAPTURE_JPEG_DIMENSIONS width="+str(metadata["width"])+" height="+str(metadata["height"])+" bytes="+str(metadata["jpeg_bytes"]),flush=True)
    alignment_log=alignment_summary(diagnostics)
    if alignment_log:
        print(alignment_log,flush=True)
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
            result=inspect_gray(gray,reference)
            # Metrics are best effort and do not affect recognition or response schema.
            try:
                from image_quality import quality_log
                print(quality_log(gray,result.get("alignment")),flush=True)
            except Exception:
                print("CAPTURE_IMAGE_QUALITY_UNAVAILABLE",flush=True)
            return result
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
    for attempt in (1,2,3):
        report.update(attempts=attempt,status="FIRST_ATTEMPT_FAILED" if attempt==1 else "RETRY_FAILED")
        try:
            sample=capture_fn(payload,did,decoder=decoder)
        except FrameDecodeError as error:
            # Only definite decoder 404s can request another provider URL.
            # Do not replay ambiguous cloud actions, auth errors or rate limits.
            if error.reason!="UPSTREAM_NOT_FOUND" or attempt==3:
                raise
            delay=(3,7)[attempt-1]
            if monotonic()-started+delay>=20:
                report["status"]="RETRY_BUDGET_EXHAUSTED"
                raise
            pause(delay)
            if monotonic()-started>=20:
                report["status"]="RETRY_BUDGET_EXHAUSTED"
                raise
            print("INTEGRATED_CAPTURE_RETRY_START reason=UPSTREAM_NOT_FOUND attempt="+str(attempt+1),flush=True)
        else:
            report["status"]="FIRST_ATTEMPT_SUCCEEDED" if attempt==1 else "RETRY_SUCCEEDED"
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
    from sampling_window import sampling_mode
    # Resolve once per request; all existing bounded retries retain that mode.
    mode=sampling_mode(os.environ,time.time())
    def retry_capture(payload,did,decoder):
        if mode=="staggered":
            from live_frame_check import extract_staggered_calibration_frames
            decoder=extract_staggered_calibration_frames
        return capture_with_404_retry(payload,did,decoder,report)
    print("CAPTURE_SAMPLING_MODE "+mode,flush=True)
    result=calibration_sample(data,key,frame_capture=retry_capture,include_image=include_snapshot,multi_frame=True)
    result["capture_retry"]=report
    if report["attempts"]>=2 or report["status"]=="RETRY_BUDGET_EXHAUSTED":
        print("INTEGRATED_CAPTURE_RETRY_RESULT status="+report["status"]+
              " attempts="+str(report["attempts"]),flush=True)
    result["session"]=session_readiness(data,key)
    if result["status"]=="CALIBRATION_SAMPLE_READY":
        result["status"]="INTEGRATED_CHECK_COMPLETE"
        result["purpose"]="advisory_only"
    return result


def integrated_check_from_home_assistant(data,key,frame_cache,*,now=None,wait_seconds=0):
    """Read the newest authenticated HA JPEG for the main advisory monitor."""
    required={"revision","envelope","expected_device_id","alignment_reference","previous_clock"}
    if not isinstance(data,dict) or not required.issubset(data) or set(data)-required-{"include_snapshot","expected_fingerprint"}:
        raise ValueError("INTEGRATED_REQUEST_INVALID")
    data=dict(data)
    expected=data.pop("expected_fingerprint",None)
    if expected is not None and (not isinstance(expected,str) or not re.fullmatch(r"[0-9a-f]{16}",expected)):
        raise ValueError("INTEGRATED_REQUEST_INVALID")
    include_snapshot=data.pop("include_snapshot",False)
    if type(include_snapshot) is not bool:
        raise ValueError("INTEGRATED_REQUEST_INVALID")
    revision=data["revision"]
    if type(revision) is not int or revision<1 or revision>=2147483647:
        raise ValueError("INTEGRATED_REQUEST_INVALID")
    if not isinstance(data["expected_device_id"],str) or not re.fullmatch(r"[0-9]{1,24}",data["expected_device_id"]):
        raise ValueError("INTEGRATED_REQUEST_INVALID")
    reference_parts(data["alignment_reference"])
    fixed_now=None if now is None else int(now)
    def wall_now():
        return int(time.time()) if fixed_now is None else fixed_now
    base={"revision":revision,"monitoring_enabled":False,"fresh_frame_verified":False,
          "purpose":"advisory_only",
          # Home Assistant owns the Xiaomi session for this source. The legacy
          # Apps Script Xiaomi token is not used or refreshed on this path.
          "session":{"status":"HOME_ASSISTANT_SESSION","renewal_performed":False},
          "capture_source":"HOME_ASSISTANT",
          "capture_retry":{"attempts":0,"status":"NOT_ATTEMPTED"}}
    if type(wait_seconds) is not int or not 0 <= wait_seconds <= 30:
        raise ValueError("INTEGRATED_REQUEST_INVALID")
    frame=(frame_cache.by_fingerprint(expected,now=wall_now()) if expected is not None
           else frame_cache.latest(now=wall_now()))
    if expected is None and frame is None and wait_seconds:
        deadline=time.monotonic()+wait_seconds
        while frame is None:
            remaining=deadline-time.monotonic()
            if remaining <= 0:
                break
            time.sleep(min(0.25,remaining))
            if time.monotonic()>deadline:
                break
            frame=frame_cache.latest(now=wall_now())
            if time.monotonic()>deadline:
                frame=None
                break
    if frame is None:
        return dict(base,status="CAPTURE_FAILED",failure_reason="HA_FRAME_UNAVAILABLE",
                    freshness={"status":"HA_FRAME_UNAVAILABLE","verified":False})
    diagnostics=diagnose(frame["jpeg"],data["alignment_reference"])
    freshness=freshness_candidate(diagnostics.get("clock_candidate"),frame["captured_at"],wall_now(),
                                  data["previous_clock"])
    result=dict(base,status="INTEGRATED_CHECK_COMPLETE",fingerprint=frame["fingerprint"],
                diagnostics=diagnostics,freshness=freshness,captured_at=frame["captured_at"],
                capture_retry={"attempts":1,"status":"FIRST_ATTEMPT_SUCCEEDED"})
    reflection={"status":"REFLECTION_NOT_RUN","candidate":None,"validated":False}
    if (freshness.get("status")=="CLOCK_AGE_CANDIDATE_OK"
            and diagnostics.get("recognition",{}).get("status")!="ADVISORY_CANDIDATE"):
        try:
            from reflection_shadow import observe as observe_reflection
            observed=observe_reflection(frame["jpeg"])
            expected_validation={"REFLECTION_CANDIDATE":True,"REFLECTION_UNCERTAIN":False}
            if (isinstance(observed,dict) and observed.get("status") in expected_validation and
                    observed.get("validated") is expected_validation.get(observed.get("status"))):
                reflection=observed
            else:
                reflection={"status":"REFLECTION_UNAVAILABLE","candidate":None,"validated":False}
        except Exception:
            print("CAPTURE_REFLECTION_SHADOW_UNAVAILABLE",flush=True)
            reflection={"status":"REFLECTION_UNAVAILABLE","candidate":None,"validated":False}
    result["reflection_shadow"]=reflection
    # The ONNX reader is an independent, advisory-only same-frame fallback.
    if freshness.get("status")=="CLOCK_AGE_CANDIDATE_OK":
        try:
            from segment_shadow import advisory
            ai=advisory(frame)
            if ai and ai.get("fingerprint")==frame["fingerprint"]:
                legacy=diagnostics.get("recognition",{})
                expected=[]
                if legacy.get("status")=="ADVISORY_CANDIDATE":
                    expected.append(legacy.get("candidate"))
                if reflection.get("status")=="REFLECTION_CANDIDATE":
                    expected.append(abs(reflection["candidate"]))
                if all(d==int(ai["digits"]) for d in expected):
                    result["onnx_advisory"]=ai
                    print("ONNX_ADVISORY candidate fingerprint="+frame["fingerprint"]+
                          " source="+ai["source"]+" digits="+ai["digits"]+
                          " validated=false alert_eligible=false",flush=True)
        except Exception:
            print("ONNX_ADVISORY unavailable phase=integrated",flush=True)
    if include_snapshot:
        result["image_b64"]=base64.b64encode(frame["jpeg"]).decode("ascii")
        result["jpeg_bytes"]=len(frame["jpeg"])
    print("HA_SOURCE_INTEGRATED status="+freshness.get("status","UNAVAILABLE")+
          " fingerprint="+frame["fingerprint"]+" shadow_only=1",flush=True)
    return result
