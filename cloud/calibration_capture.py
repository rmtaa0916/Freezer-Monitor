"""Manual private calibration capture. No permanent server storage or public image URL."""
import base64
import hashlib
import os
import subprocess
import time
from monitor_readiness import freshness_candidate, session_readiness, parse_clock
from display_diagnostics import decode_gray, inspect_gray
from capture_metadata import jpeg_metadata
from alignment_telemetry import alignment_summary
from panel_alignment import make_reference, reference_parts as legacy_reference_parts
import panel_profile_f09
import panel_profile_f10


def reference_parts(reference):
    if isinstance(reference,str) and reference.startswith(panel_profile_f10.PREFIX):
        return panel_profile_f10.reference_parts(reference)
    if isinstance(reference,str) and reference.startswith(panel_profile_f09.PREFIX):
        return panel_profile_f09.reference_parts(reference)
    return legacy_reference_parts(reference)
from live_frame_check import check_frame, capture, extract_calibration_jpeg, extract_calibration_frames, FrameDecodeError

def relaxed_threshold_evidence(primary, others, conflict=False):
    """Conditional asymmetric fit/margin limits for an unvalidated advisory."""
    observations=[q for q in (primary,*others) if isinstance(q,dict)]
    confident={}
    for key in ("left","right"):
        confident[key]=sorted({q[key]["hypothesis"] for q in observations
            if isinstance(q.get(key),dict) and q[key].get("status")=="DIGIT_CANDIDATE"
            and type(q[key].get("hypothesis")) is int and 0<=q[key]["hypothesis"]<=9})
    out=dict(candidate=None,conflict=bool(conflict),**confident)
    if conflict or primary.get("sign_candidate")!="NEGATIVE":
        return out
    digits=[]
    for key,max_fit,min_margin in (("left",.075,.0065),("right",.095,.012)):
        d=primary.get(key,{})
        fit=d.get("fit_error"); margin=d.get("margin"); digit=d.get("hypothesis")
        # Higher right fit error is eligible only with stronger discrimination.
        if key=="right" and type(fit) in (int,float) and fit>.080:
            min_margin=.025
        if (d.get("status") not in ("DIGIT_CANDIDATE","DIGIT_AMBIGUOUS")
            or type(digit) is not int or not 0<=digit<=9
            or type(fit) not in (int,float) or not 0<=fit<=max_fit
            or type(margin) not in (int,float) or not min_margin<=margin<=1):
            return out
        if any(v!=digit for v in confident[key]):
            out["conflict"]=True
            return out
        digits.append(digit)
    out["candidate"]=10*digits[0]+digits[1]
    return out


def relaxed_threshold_consensus(evaluated):
    """Require advancing fresh frames and reject every confident contradiction."""
    eligible=[]
    seen=set()
    for frame,diag,fresh,qualified,candidate in evaluated:
        if (fresh.get("status")!="CLOCK_AGE_CANDIDATE_OK"
            or diag.get("alignment",{}).get("status")!="ALIGNMENT_OK"):
            continue
        fingerprint=hashlib.sha256(frame).digest()
        if fingerprint in seen:
            continue
        seen.add(fingerprint)
        stamp=parse_clock(diag.get("clock_candidate"))
        if stamp is None:
            return "CLOCK_INVALID",None,0
        e=diag.get("_relaxed_threshold",{})
        eligible.append((stamp,e,candidate if qualified else None))
    clocks=[row[0] for row in eligible]
    if len(clocks)<2 or any(b<=a for a,b in zip(clocks,clocks[1:])) or clocks[-1]-clocks[0]>4:
        return "INSUFFICIENT_FRESH_FRAMES",None,0
    candidates=[e.get("candidate") for _,e,_ in eligible if type(e.get("candidate")) is int]
    if any(e.get("conflict") for _,e,_ in eligible) or len(set(candidates))>1:
        return "CONFLICT",None,len(candidates)
    if len(candidates)<2:
        return "UNCERTAIN",None,len(candidates)
    n=candidates[0]
    if any((strict is not None and strict!=n)
           or any(v!=n//10 for v in e.get("left",[]))
           or any(v!=n%10 for v in e.get("right",[]))
           for _,e,strict in eligible):
        return "CONFLICT",None,len(candidates)
    return "ADVISORY_AGREEMENT",n,len(candidates)


def without_relaxed_threshold(diag):
    return {k:v for k,v in diag.items() if k!="_relaxed_threshold"}


def select_frame(frames,reference,started,finished,previous,shadow_frames=None):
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
    # Publish only a separate advisory result. Never alter strict selection or alerts.
    relaxed_advisory=None
    try:
        status,n,count=relaxed_threshold_consensus(evaluated)
        if status=="ADVISORY_AGREEMENT" and type(n) is int and 0<=n<=99 and count>=2:
            agreeing=[row for row in evaluated
                      if row[2].get("status")=="CLOCK_AGE_CANDIDATE_OK"
                      and row[1].get("alignment",{}).get("status")=="ALIGNMENT_OK"
                      and row[1].get("_relaxed_threshold",{}).get("candidate")==n]
            observed=max(agreeing,key=lambda row:parse_clock(row[1]["clock_candidate"]))
            relaxed_advisory=dict(status="ADVISORY_AGREEMENT",temperature_c=-n,
                agreeing_frames=count,clock_candidate=observed[1]["clock_candidate"],
                fingerprint=hashlib.sha256(observed[0]).hexdigest()[:16],
                validated=False,alert_eligible=False,method="RELAXED_THRESHOLD_V1")
        print("LIVE_RELAXED_THRESHOLD status="+status+" agreeing_frames="+str(count)
              +" advisory_temperature="+(str(-n) if n is not None else "NONE")
              +" shadow_only=1",flush=True)
    except Exception:
        print("LIVE_RELAXED_THRESHOLD status=ERROR shadow_only=1",flush=True)
    evaluated=[(frame,without_relaxed_threshold(diag),fresh,qualified,candidate)
               for frame,diag,fresh,qualified,candidate in evaluated]
    if shadow_frames is not None:
        eligible=[x for x in evaluated if x[2]["status"]=="CLOCK_AGE_CANDIDATE_OK"]
        try:
            clocks=[parse_clock(x[1].get("clock_candidate")) for x in eligible]
        except (ValueError,TypeError,OverflowError):
            clocks=None
        # Distinct JPEG bytes alone do not establish distinct camera observations.
        # Reject the whole shadow sequence on repeated, reversed or widely spaced
        # camera clocks. Legacy selection below keeps its existing behavior.
        if clocks is not None and all(b>a for a,b in zip(clocks,clocks[1:])) and (
                not clocks or clocks[-1]-clocks[0]<=4):
            shadow_frames.extend(x[0] for x in eligible)
    # A new native/segment fallback must recur in a distinct, advancing
    # fresh frame of this same acquisition before it may become advisory.
    gated=[]
    for row in evaluated:
        frame,diag,fresh,qualified,candidate=row
        if qualified and diag.get("recognition",{}).get("live_consensus_fallback") is True:
            stamp=parse_clock(diag.get("clock_candidate"))
            agreeing=[other for other in evaluated if other[0]!=frame and other[3] and other[4]==candidate
                      and stamp is not None and parse_clock(other[1].get("clock_candidate")) is not None
                      and 0<abs(parse_clock(other[1]["clock_candidate"])-stamp)<=4]
            if not agreeing:
                diag=dict(diag,recognition=dict(diag["recognition"],status="DIGIT_PAIR_UNCERTAIN",candidate=None))
                row=(frame,diag,fresh,False,None)
        gated.append(row)
    evaluated=gated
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
    if relaxed_advisory is not None and not conflict:
        diag["relaxed_advisory"]=relaxed_advisory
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
    shadow_frames=[]
    if multi_frame:
        sample,diagnostics,freshness=select_frame(frames,reference,started,finished,previous,shadow_frames)
    else:
        sample=frames[0]
        diagnostics=without_relaxed_threshold(diagnose(sample,reference))
        freshness=freshness_candidate(diagnostics.get("clock_candidate"),started,finished,previous)
    reply={**result,"jpeg_bytes":len(sample),"fingerprint":hashlib.sha256(sample).hexdigest()[:16],
           "diagnostics":diagnostics,"freshness":freshness,
           "session":session_readiness(data,key),"status":"CALIBRATION_SAMPLE_READY",
           "purpose":"manual_calibration_only"}
    # Diagnostic-only recovery search; selected capture and reply are unchanged.
    if multi_frame and freshness.get("status")=="CLOCK_AGE_CANDIDATE_OK":
        try:
            from adaptive_live_shadow import observe as observe_adaptive
            handoff={}
            if not observe_adaptive(sample,diagnostics,sequence_frames=shadow_frames,handoff=handoff):
                from profile_v2_live_shadow import observe as observe_profile
                if not observe_profile(sample,diagnostics):
                    from recovery_shadow import observe
                    observe(sample,diagnostics,reference)
            if handoff:
                # Separate authenticated response field: never overwrite legacy alignment, reading or alert input.
                reply['adaptive_recognition']=handoff
        except Exception:
            print("CAPTURE_SHADOW_GEOMETRY_UNAVAILABLE",flush=True)
    if (multi_frame and freshness.get("status")=="CLOCK_AGE_CANDIDATE_OK"
            and diagnostics.get("recognition",{}).get("status")!="ADVISORY_CANDIDATE"
            and os.environ.get("FREEZER_REFLECTION_SHADOW_ROIS")):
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
    if not isinstance(data,dict) or set(data) not in ({"image_b64","fingerprint"},{"image_b64","fingerprint","alignment_reference"},{"image_b64","fingerprint","alignment_profile"}):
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
                "diagnostics":without_relaxed_threshold(diagnose(jpeg,data["alignment_reference"]))}
    profile=data.get("alignment_profile")
    if profile is not None and profile!="F09":raise ValueError("REFERENCE_PROFILE_INVALID")
    ref=panel_profile_f09.enroll(decode_gray(jpeg)) if profile=="F09" else make_reference(decode_gray(jpeg))
    return {"status":"ALIGNMENT_REFERENCE_READY","version":9 if profile=="F09" else 1,"reference":ref,
            "fingerprint":fingerprint,"monitoring_enabled":False}


def compare_live_recognition(gray, reference, primary):
    """Compare same-frame recognition; never loosen the existing physical gates."""
    if not isinstance(reference,str) or primary.get("alignment",{}).get("status")!="ALIGNMENT_OK":
        return primary
    if reference.startswith(panel_profile_f10.PREFIX):
        _, f09_ref=panel_profile_f10.reference_parts(reference)
        f10_ref=reference
    elif reference.startswith(panel_profile_f09.PREFIX):
        f09_ref=reference
        f10_ref=None
        # Optional existing hash-checked private calibration reference, comparison only.
        image=os.environ.get("FREEZER_ADAPTIVE_REFERENCE_JPEG_B64","")
        digest=os.environ.get("FREEZER_ADAPTIVE_REFERENCE_SHA256","")
        if image and digest and len(image)<=44000:
            candidate="F10:"+digest+":"+image+":"+f09_ref[len(panel_profile_f09.PREFIX):]
            try:
                panel_profile_f10.reference_parts(candidate)
                f10_ref=candidate
            except (ValueError,TypeError):
                pass
    else:
        return primary

    from concurrent.futures import ThreadPoolExecutor
    from digit_candidate import recognize_pair

    def crop_consensus():
        # Use the already checked F09 alignment, or compute it independently
        # when the primary uses projective geometry.
        a=primary.get("alignment",{})
        if a.get("profile")!="F09":
            a=panel_profile_f09.locate(gray,f09_ref)
        if a.get("status")!="ALIGNMENT_OK":
            return None
        def read(dx,dy):
            def cut(box):
                x,y,X,Y=box
                return panel_profile_f09.crop(gray,(x+dx,y+dy,X+dx,Y+dy),a)
            q=recognize_pair(cut(panel_profile_f09.LEFT),cut(panel_profile_f09.RIGHT))
            sign=panel_profile_f09.negative_sign(cut(panel_profile_f09.SIGN))
            q["sign_candidate"]="NEGATIVE" if sign else "UNVERIFIED"
            if not sign:
                q.update(status="DIGIT_PAIR_UNCERTAIN",candidate=None)
            return q
        observed=[]
        for dy in (-1,0,1):
            for dx in (-1,0,1):
                q=read(dx,dy)
                if q.get("status")=="ADVISORY_CANDIDATE":
                    observed.append((dx,dy,q))
        values={q["candidate"] for _,_,q in observed}
        adjacent=any(abs(x-X)+abs(y-Y)==1 for i,(x,y,_) in enumerate(observed) for X,Y,_ in observed[i+1:])
        if len(values)!=1 or not adjacent:
            return {"status":"DIGIT_PAIR_UNCERTAIN","candidate":None,"validated":False,
                    "crop_count":len(observed),"conflict":len(values)>1}
        q=min((q for _,_,q in observed),key=lambda q:q["left"]["fit_error"]+q["right"]["fit_error"])
        return dict(q,crop_count=len(observed),conflict=False)

    def projective():
        if not f10_ref:
            print("LIVE_PROJECTIVE_REASON reference_unavailable",flush=True)
            return None
        try:
            out=panel_profile_f10.inspect(gray,f10_ref)
        except Exception as exc:
            print("LIVE_PROJECTIVE_REASON "+type(exc).__name__,flush=True)
            return None
        alignment=out.get("alignment",{})
        if alignment.get("status")!="ALIGNMENT_OK" or alignment.get("profile")!="F10" or alignment.get("method")!="FULL_FRAME_PROJECTIVE":
            reason=out.get("full_frame_alignment",alignment).get("reason","UNAVAILABLE")
            if reason not in ("FEATURES_INSUFFICIENT","MATCHES_INSUFFICIENT","INLIERS_INSUFFICIENT","LANDMARK_COVERAGE_INSUFFICIENT","ANCHOR_CORRELATION_FAILED","GEOMETRY_INVALID","REPROJECTION_ERROR","PROJECTIVE_POLE","PANEL_OUT_OF_FRAME","SCALE_OUT_OF_RANGE","DIGITS_TOO_SMALL"):
                reason="UNAVAILABLE"
            print("LIVE_PROJECTIVE_REASON "+reason,flush=True)
            return None
        return out.get("recognition")


    def native_and_segments():
        # F09's checked similarity transform is a full native-pixel mapping;
        # it does not require a second private full-frame calibration JPEG.
        import cv2
        import numpy as np
        from panel_alignment import transform
        from digit_candidate import PATTERNS
        alignment=primary.get("alignment",{})
        if alignment.get("profile")!="F09":
            alignment=panel_profile_f09.locate(gray,f09_ref)
        if alignment.get("status")!="ALIGNMENT_OK":
            return None
        p=primary.get("recognition",{})
        params=tuple(alignment[k] for k in ("dx","dy","scale","angle"))
        points=panel_profile_f10.PANEL
        H=cv2.getPerspectiveTransform(points,np.float32(transform(points,params,panel_profile_f09.CENTER)))
        def segment_vote(raw,w):
            a=np.frombuffer(raw,dtype=np.uint8).reshape(11,w).astype(float)
            lo,hi=np.percentile(a,[10,95])
            if hi-lo<45:
                return {"status":"DIGIT_LOW_CONTRAST"}
            a=np.clip((a-lo)/(hi-lo),0,1)
            # Probe the center of each physical segment, away from junctions.
            yy,xx=np.indices(a.shape,dtype=float)
            xL=w*.25;xR=w*.71;xM=(xL+xR)/2
            t=11*.16;m=11*.49;bot=11*.81
            centers=((xM,t),(xR,(t+m)/2),(xR,(m+bot)/2),
                     (xM,bot),(xL,(m+bot)/2),(xL,(t+m)/2),(xM,m))
            strengths=[]
            for x,y in centers:
                dist=(xx-x)**2+(yy-y)**2
                mask=dist<=1.35**2
                if not np.any(mask):
                    return {"status":"DIGIT_INPUT_REJECTED"}
                strengths.append(float(a[mask].mean()))
            # No forced binary digit: abstain on intermediate segment evidence.
            if any(.32<v<.62 for v in strengths):
                return {"status":"DIGIT_AMBIGUOUS"}
            pattern="".join("1" if v>=.62 else "0" for v in strengths)
            if pattern not in PATTERNS:
                return {"status":"DIGIT_AMBIGUOUS"}
            return {"status":"DIGIT_CANDIDATE","hypothesis":PATTERNS.index(pattern)}
        native={};segments={};wide={}
        for key,box,w in (("left",panel_profile_f09.LEFT,9),("right",panel_profile_f09.RIGHT,8)):
            q=panel_profile_f10.native_digit(gray,H,box)
            native[key]=q
            # Wider physical templates retain the original fit and margin gates.
            # This is not an arbitrary reduction of the confidence threshold.
            wide[key]=q if q.get("status")=="DIGIT_CANDIDATE" else panel_profile_f10.native_digit(gray,H,box,wide_geometry=True)
            segments[key]=segment_vote(panel_profile_f09.crop(gray,box,alignment),w)
        sign=panel_profile_f09.negative_sign(panel_profile_f09.crop(gray,panel_profile_f09.SIGN,alignment))
        def pair(values):
            ok=all(values[k].get("status")=="DIGIT_CANDIDATE" for k in ("left","right"))
            return dict(values,status="ADVISORY_CANDIDATE" if ok and sign else "DIGIT_PAIR_UNCERTAIN",
                        candidate=10*values["left"]["hypothesis"]+values["right"]["hypothesis"] if ok and sign else None,
                        validated=False,sign_candidate="NEGATIVE" if sign else "UNVERIFIED")
        def fits(q):
            return "/".join(str(q.get(k,{}).get("fit_error","NA"))+":"+str(q.get(k,{}).get("margin","NA")) for k in ("left","right"))
        n,w,v=pair(native),pair(wide),pair(segments)
        print("LIVE_DIGIT_DIAGNOSTICS sign="+("NEGATIVE" if sign else "UNVERIFIED")+
              " primary_fit="+fits(p)+" native_fit="+fits(n)+" wide_fit="+fits(w)+
              " primary_digits="+"/".join(p.get(k,{}).get("status","UNKNOWN") for k in ("left","right")),flush=True)
        return n,w,v

    def safe(fn):
        try:
            return fn()
        except Exception:
            return None
    with ThreadPoolExecutor(max_workers=2) as pool:
        crops=pool.submit(safe,crop_consensus)
        full=pool.submit(safe,projective)
        native_future=pool.submit(safe,native_and_segments)
        b,c=crops.result(),full.result()
        d,e,g=native_future.result() or (None,None,None)
    a=primary.get("recognition",{})
    def valid(q):
        return (isinstance(q,dict) and q.get("status")=="ADVISORY_CANDIDATE"
                and q.get("validated") is False and q.get("sign_candidate")=="NEGATIVE"
                and type(q.get("candidate")) is int and 0<=q["candidate"]<=99)
    def label(q):
        return "CANDIDATE" if valid(q) else "UNAVAILABLE" if q is None else "UNCERTAIN"
    accepted=[q for q in (a,b,c,d,e,g) if valid(q)]
    conflict=len({q["candidate"] for q in accepted})>1 or bool(b and b.get("conflict"))
    result=primary
    selected="PRIMARY" if valid(a) else "NONE"
    # Crop consensus may restore an advisory result only when independently
    # supported by full-frame recognition and no confident nominal digit disagrees.
    if not valid(a) and valid(b) and valid(c) and not conflict:
        n=b["candidate"]
        compatible=all(a.get(k,{}).get("status")!="DIGIT_CANDIDATE"
                       or a[k].get("hypothesis")==expected
                       for k,expected in (("left",n//10),("right",n%10)))
        if compatible:
            result=dict(primary,recognition=dict(b,validated=False))
            selected="CROP_PROJECTIVE_AGREEMENT"
    elif not valid(a) and not conflict and valid(g) and (valid(d) or valid(e)):
        # Native and independent segment pattern must agree. Do not override
        # a confidently contrary digit from the original or native estimator.
        n=g["candidate"]
        source=d if valid(d) else e
        compatible=all(q.get(k,{}).get("status")!="DIGIT_CANDIDATE" or q[k].get("hypothesis")==expected
                       for q in (a,d or {},e or {}) for k,expected in (("left",n//10),("right",n%10)))
        if compatible:
            result=dict(primary,recognition=dict(source,validated=False,live_consensus_fallback=True))
            selected="NATIVE_SEGMENT_AGREEMENT"
    elif conflict and valid(a):
        result=dict(primary,recognition=dict(a,status="DIGIT_PAIR_UNCERTAIN",candidate=None,validated=False))
        selected="ABSTAIN_CONFLICT"
    try:
        result=dict(result,_relaxed_threshold=relaxed_threshold_evidence(a,(b,c,d,e,g),conflict))
    except Exception:
        pass
    print("LIVE_RECOGNITION_MATRIX primary="+label(a)+" crop="+label(b)+" projective="+label(c)+
          " native="+label(d)+" wide="+label(e)+" segments="+label(g)+
          " crop_count="+str(b.get("crop_count",0) if b else 0)+
          " conflict="+str(int(conflict))+" selected="+selected,flush=True)
    return result


def subpixel_reference_route(reference, alignment):
    """Normalize the original reference to the independently validated F09 route."""
    if not isinstance(reference,str):
        return None,"UNKNOWN","REFERENCE_TYPE"
    if reference.startswith(panel_profile_f10.PREFIX):
        try:
            _,reference=panel_profile_f10.reference_parts(reference)
        except (ValueError,TypeError):
            return None,"F10","REFERENCE_INVALID"
        route="F10_F09_FALLBACK"
    elif reference.startswith(panel_profile_f09.PREFIX):
        route="F09"
    else:
        return None,"OTHER","REFERENCE_UNSUPPORTED"
    if not isinstance(alignment,dict) or alignment.get("status")!="ALIGNMENT_OK":
        return None,route,"ALIGNMENT_UNVERIFIED"
    if alignment.get("profile")!="F09":
        return None,route,"ALIGNMENT_NOT_F09"
    return reference,route,"READY"


def reconcile_subpixel_advisory(evidence, nominal, results):
    """Corroborate nominal hypotheses with both refined template families.
    Only the separate unvalidated advisory changes, never strict recognition.
    """
    if not isinstance(evidence,dict) or not evidence:
        return evidence
    out=dict(evidence)
    def valid(q):
        return (isinstance(q,dict) and q.get("status")=="ADVISORY_CANDIDATE"
                and q.get("sign_candidate")=="NEGATIVE" and q.get("validated") is False
                and type(q.get("candidate")) is int and 0<=q["candidate"]<=99)
    good=[q["candidate"] for q in results if valid(q)]
    existing=out.get("candidate")
    values=set(good+([existing] if type(existing) is int else []))
    if (out.get("conflict") or len(values)>1 or any(
            any(d!=n//10 for d in out.get("left",[])) or
            any(d!=n%10 for d in out.get("right",[])) for n in values)):
        return dict(out,candidate=None,conflict=True)
    if (existing is None and len(results)==3 and valid(results[0])
            and (valid(results[1]) or valid(results[2]))
            and nominal.get("sign_candidate")=="NEGATIVE"):
        n=results[0]["candidate"]
        if all(nominal.get(k,{}).get("status") in ("DIGIT_CANDIDATE","DIGIT_AMBIGUOUS")
               and nominal[k].get("hypothesis")==d
               for k,d in (("left",n//10),("right",n%10))):
            out["candidate"]=n
    return out


def compare_subpixel_geometry(gray, reference, primary):
    """Live diagnostic comparison; no changes to accepted readings.
    Static anchor registration and right-digit geometry are fitted independently
    of the ambiguous left digit. All ten hypotheses retain the same gates.
    """
    a=primary.get("alignment",{})
    reference,route,status=subpixel_reference_route(reference,a)
    print("LIVE_SUBPIXEL_DISPATCH route="+route+" status="+status,flush=True)
    if status!="READY":
        return primary
    import numpy as np
    import cv2
    from concurrent.futures import ThreadPoolExecutor
    from panel_alignment import rank,transform,plane
    from digit_candidate import bank,recognize_pair
    p=plane(gray)
    params=tuple(a[k] for k in ("dx","dy","scale","angle"))
    refs=panel_profile_f09.reference_parts(reference)
    dx,dy,z,angle=params
    candidates=[(dx+x,dy+y,z,angle) for x in (-.5,-.25,0,.25,.5) for y in (-.5,-.25,0,.25,.5)]
    ranked=rank(p,refs,candidates,points=panel_profile_f09.POINTS,
                slices=panel_profile_f09.SLICES,center=panel_profile_f09.CENTER)
    if not ranked:
        print("LIVE_SUBPIXEL_SKIP reason=ANCHOR_RANK_EMPTY",flush=True)
        return primary
    score,refined,anchors=ranked[0]
    if score<.83 or min(anchors)<.72 or score+0.0001<a["score"]:
        refined=params
    def sampled(box,geometry):
        x,y,X,Y=box
        pts=np.array([(i,j) for j in range(y,Y) for i in range(x,X)],dtype=np.float32)
        q=transform(pts,geometry,panel_profile_f09.CENTER)
        if not ((q[:,0]>=0)&(q[:,0]<639)&(q[:,1]>=0)&(q[:,1]<359)).all():
            raise ValueError("CROP_OUT_OF_FRAME")
        return cv2.remap(p,q[:,0].reshape(Y-y,X-x).astype(np.float32),
                           q[:,1].reshape(Y-y,X-x).astype(np.float32),
                           cv2.INTER_LINEAR).tobytes()
    def normalize(raw,w):
        v=np.frombuffer(raw,dtype=np.uint8).astype(np.float32)
        if len(v)!=w*11:raise ValueError("DIGIT_DIMENSIONS")
        lo,hi=np.percentile(v,[10,95])
        if hi-lo<45:raise ValueError("DIGIT_LOW_CONTRAST")
        return np.clip((v-lo)/(hi-lo),0,1)
    def shared(left,right):
        # The ordinary bank orders templates by physical geometry, digit, amplitude.
        # Only the right crop selects permitted geometry; never use the expected
        # freezer temperature or the left hypothesis to choose it.
        l,r=normalize(left,9),normalize(right,8)
        lb,ll=bank(9,11);rb,rl=bank(8,11)
        if len(lb)!=len(rb) or not np.array_equal(ll,rl) or len(ll)%40:
            return None
        if not np.array_equal(ll.reshape(-1,10,4)[0,:,0],np.arange(10)):
            return None
        le=np.mean((lb-l)**2,axis=1).reshape(-1,10,4).min(axis=2)
        re=np.mean((rb-r)**2,axis=1).reshape(-1,10,4).min(axis=2)
        def classify(errors):
            best=np.min(errors,axis=0)
            order=np.argsort(best)
            d=int(order[0]);fit=float(best[d]);margin=float(best[order[1]]-fit)
            return dict(status="DIGIT_CANDIDATE" if fit<=.075 and margin>=.012 else "DIGIT_AMBIGUOUS",
                        hypothesis=d,fit_error=round(fit,5),margin=round(margin,5))
        rq=classify(re)
        if rq["status"]!="DIGIT_CANDIDATE":
            return dict(status="DIGIT_PAIR_UNCERTAIN",candidate=None,right=rq,validated=False)
        right_error=re[:,rq["hypothesis"]]
        keep=right_error<=float(right_error.min())+.003
        lq=classify(le[keep])
        ok=lq["status"]=="DIGIT_CANDIDATE"
        return dict(status="ADVISORY_CANDIDATE" if ok else "DIGIT_PAIR_UNCERTAIN",
                    candidate=10*lq["hypothesis"]+rq["hypothesis"] if ok else None,
                    left=lq,right=rq,validated=False,geometry_count=int(keep.sum()))
    def check(geometry,mode):
        left,right,sign=(sampled(box,geometry) for box in
                         (panel_profile_f09.LEFT,panel_profile_f09.RIGHT,panel_profile_f09.SIGN))
        q=recognize_pair(left,right) if mode=="ordinary" else shared(left,right)
        if q is None:return None
        q["sign_candidate"]="NEGATIVE" if panel_profile_f09.negative_sign(sign) else "UNVERIFIED"
        if q["sign_candidate"]!="NEGATIVE":
            q.update(status="DIGIT_PAIR_UNCERTAIN",candidate=None)
        return q
    def safe(geometry,mode):
        try:
            return check(geometry,mode)
        except Exception as exc:
            reason=type(exc).__name__ if type(exc).__name__ in ("ValueError","TypeError","KeyError","IndexError","MemoryError","error") else "OTHER"
            print("LIVE_SUBPIXEL_METHOD_ERROR mode="+mode+" reason="+reason,flush=True)
            return None
    with ThreadPoolExecutor(max_workers=2) as pool:
        jobs=[pool.submit(safe,g,m) for g,m in
              ((refined,"ordinary"),(params,"shared"),(refined,"shared"))]
        results=[j.result() for j in jobs]
    def valid(q):
        return (isinstance(q,dict) and q.get("status")=="ADVISORY_CANDIDATE" and
                q.get("sign_candidate")=="NEGATIVE" and type(q.get("candidate")) is int
                and 0<=q["candidate"]<=99 and q.get("validated") is False)
    def describe(q):
        if q is None:return "UNAVAILABLE"
        l=q.get("left",{});r=q.get("right",{})
        return ("PASS" if valid(q) else "UNCERTAIN")+":"+str(l.get("fit_error","NA"))+":"+str(l.get("margin","NA"))+":"+str(r.get("fit_error","NA"))+":"+str(r.get("margin","NA"))
    good=[q for q in results if valid(q)]
    conflict=len({q["candidate"] for q in good})>1
    nominal=primary.get("recognition",{})
    if valid(nominal) and any(q["candidate"]!=nominal["candidate"] for q in good):conflict=True
    print("LIVE_SUBPIXEL_MATRIX refined="+describe(results[0])+" shared_integer="+describe(results[1])+
          " shared_refined="+describe(results[2])+" pass_count="+str(len(good))+
          " conflict="+str(int(conflict))+" shadow_only=1",flush=True)
    out=dict(primary,subpixel_shadow={"passing_methods":len(good),"conflict":conflict,"validated":False})
    if "_relaxed_threshold" in primary and os.environ.get("FREEZER_F38_SUBPIXEL_ADVISORY","1")=="1":
        out["_relaxed_threshold"]=reconcile_subpixel_advisory(
            primary["_relaxed_threshold"], nominal, results)
        if conflict:
            out["_relaxed_threshold"]=dict(out["_relaxed_threshold"],candidate=None,conflict=True)
    return out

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
            if isinstance(reference,str) and reference.startswith(panel_profile_f10.PREFIX):
                result=panel_profile_f10.inspect(gray,reference)
            else:
                result=(panel_profile_f09.inspect(gray,reference) if isinstance(reference,str) and reference.startswith(panel_profile_f09.PREFIX) else inspect_gray(gray,reference))
            # Independent recognizers share the same decoded live image.
            try:
                result=compare_live_recognition(gray,reference,result)
            except Exception:
                print("LIVE_RECOGNITION_MATRIX unavailable",flush=True)
            try:
                result=compare_subpixel_geometry(gray,reference,result)
            except Exception as exc:
                reason=type(exc).__name__ if type(exc).__name__ in ("ValueError","TypeError","KeyError","IndexError","MemoryError","error") else "OTHER"
                print("LIVE_SUBPIXEL_FAILURE reason="+reason,flush=True)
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
            if error.cleanup_confirmed is not True:
                print("INTEGRATED_CAPTURE_RETRY_BLOCKED cleanup=UNCONFIRMED",flush=True)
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
    if isinstance(data["alignment_reference"],str) and data["alignment_reference"].startswith(panel_profile_f10.PREFIX) and os.environ.get("FREEZER_FULL_FRAME_F10_ENABLED")!="1":
        raise ValueError("F10_NOT_ENABLED")
    reference_parts(data["alignment_reference"])
    session=session_readiness(data,key)
    if session["status"] in ("SESSION_EXPIRED","SESSION_STATUS_UNAVAILABLE"):
        return {"status":session["status"],"session":session,"revision":data["revision"],
                "monitoring_enabled":False,"fresh_frame_verified":False}
    report={"attempts":0,"status":"NOT_ATTEMPTED"}
    from sampling_window import sampling_mode
    # Resolve once per request; all existing bounded retries retain that mode.
    f09=os.environ.get("FREEZER_INTEGRATED_HLS_F09_ENABLED")=="1"
    f12=f09 and os.environ.get("FREEZER_INTEGRATED_HLS_F12_SEQUENCE_ENABLED")=="1"
    historical=f12 and os.environ.get("FREEZER_INTEGRATED_HLS_F22_HISTORICAL","1")=="1"
    adaptive=historical and os.environ.get("FREEZER_INTEGRATED_HLS_F36_ADAPTIVE","1")=="1"
    clock_safe=adaptive and os.environ.get("FREEZER_INTEGRATED_HLS_F38_CLOCK_SAFE","1")=="1"
    mode=("f36_adaptive_clock_safe" if clock_safe else "f36_adaptive") if adaptive else "f22_historical_fixed_sequence" if historical else ("f12_same_stream_sequence" if f12 else ("f09_same_stream" if f09 else sampling_mode(os.environ,time.time())))
    def retry_capture(payload,did,decoder):
        if historical:
            from hls_transport_diagnostic import capture_historical_for_integrated
            if adaptive:
                from live_frame_check import extract_clock_safe_calibration_frames
                return capture_historical_for_integrated(
                    payload,did,sequence_decoder=extract_clock_safe_calibration_frames if clock_safe else extract_calibration_frames,
                    report=report,adaptive=True,
                    profile_fallback=os.environ.get("FREEZER_INTEGRATED_HLS_F37_PROFILE_FALLBACK","1")=="1")
            return capture_historical_for_integrated(payload,did,sequence_decoder=extract_calibration_frames,report=report)
        if f09:
            from hls_transport_diagnostic import capture_for_integrated
            report.update(attempts=1,status="FIRST_ATTEMPT_FAILED")
            if f12:
                sample=capture_for_integrated(payload,did,sequence_decoder=extract_calibration_frames)
            else:
                sample=capture_for_integrated(payload,did)
            report["status"]="FIRST_ATTEMPT_SUCCEEDED"
            return sample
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
