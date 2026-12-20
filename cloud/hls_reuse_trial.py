"""Finite, authenticated staging-only HLS experiment; never used by scheduled integrated checks."""
import hashlib
import json
import os
import re
import time
import threading
from types import SimpleNamespace
from urllib.parse import urlsplit

import imageio_ffmpeg
from live_frame_check import (AuthData, CloudApi, CAPTURE_LOCK, TARGET_MODEL,
    TARGET_NAME, candidate_inventory)
from hls_transport_diagnostic import TransportSession, _stop_valid, _read_stream_status, direct_playlist_get
from hls_provisioning_contract import inspect_provisioning, GUARD_SECONDS
from cloud_oauth_bootstrap import SESSION_SCOPE
from session_vault import unseal
from persistent_hls import PersistentHLSDecoder
from secure_hls_origin import SecureHLSOrigin
from display_diagnostics import clock_candidate, decode_gray
from monitor_readiness import parse_clock

SERVICE_ID = "srv-dcbcvkp7lnhs73ecbn80"
MANUAL_STAGING_PILOT_END = "1797753556"
MANUAL_BACKOFF_SECONDS = 240
MANUAL_MAX_ATTEMPTS = 2
MANUAL_WINDOW_MAX_SECONDS = 1500
# Replaced with a finite, UTC-bound staging experiment at candidate preparation.
TRIAL_START = 1797740508
TRIAL_END = 1797740910
HOLD_SECONDS = 25
STALE_SECONDS = 10
RETRY_BACKOFF = 10
# Scheduled starts have been observed at minute :03/:08. Reserve :03+:45
# and the final 40 seconds before the subsequent scheduled capture.
ADMIT_FIRST, ADMIT_LAST = 240, 260
END_PHASE = 640

def stage_identity(config):
    return (config.get("RENDER_SERVICE_ID") == SERVICE_ID and
            config.get("FREEZER_CALIBRATION_ENABLED") == "1" and
            config.get("FREEZER_HLS_TRANSPORT_DIAGNOSTIC_ENABLED") == "1")

def on_demand_until(config, now):
    """Explicit short-lived, staging-only manual admission; no scheduled polling."""
    raw=config.get("FREEZER_ON_DEMAND_TRIAL_UNTIL_UTC",MANUAL_STAGING_PILOT_END)
    if not stage_identity(config) or not re.fullmatch(r"[0-9]{10}",raw):
        return None
    until=int(raw)
    return until if now+max(315,HOLD_SECONDS)+82 <= until <= now+MANUAL_WINDOW_MAX_SECONDS else None

def enabled(config=None, now=None):
    config = os.environ if config is None else config
    now = time.time() if now is None else now
    return stage_identity(config) and (TRIAL_START <= now < TRIAL_END or on_demand_active(config,now))

def on_demand_active(config,now):
    raw=config.get("FREEZER_ON_DEMAND_TRIAL_UNTIL_UTC",MANUAL_STAGING_PILOT_END)
    return bool(re.fullmatch(r"[0-9]{10}",raw) and now < int(raw) <= now+MANUAL_WINDOW_MAX_SECONDS)

def safe_slot(now):
    slot = int(now // 300)
    return slot if slot == TRIAL_START//300 and ADMIT_FIRST <= now-slot*300 <= ADMIT_LAST else None

def arm(slot):
    # This single authorized slot tests one owner and three external reads.
    return "REUSE"

def reconnect_allowed(record,result,attempt,mono,wall):
    started=record.get("started_mono")
    return bool(record.get("paired_state_probe") and attempt==1 and
                result["first_frame_success"] and result["reason"]=="DECODER_EOF" and
                result["cleanup"]=="STOP_CONFIRMED" and started is not None and
                mono-started>=MANUAL_BACKOFF_SECONDS and record["end"]-wall>=90)

def read_trial_camera_clock(frame, wall=time.time):
    try:
        value=parse_clock(clock_candidate(decode_gray(frame.jpeg)))
        now=wall()
        return value if -2<=now-value<=12 else None
    except Exception:
        return None

def wait_for_publication(url, *, get, clock, cancel, deadline, observe):
    """Read one unchanged provider URL; never starts or refreshes a session."""
    opened=clock()
    end=min(opened+30,deadline)
    for index, offset in enumerate((0,5,15,27),1):
        delay=max(0,opened+offset-clock())
        if clock()+delay+.25 >= end or cancel.is_set():
            return "PUBLICATION_WINDOW_ENDED"
        if delay and cancel.wait(delay):
            return "CANCELLED"
        left=end-clock()
        if left<=.25 or cancel.is_set():
            return "PUBLICATION_WINDOW_ENDED"
        data=get(url,monotonic=clock,timeout=min(2.,left))
        status=data.get("https_status")
        valid=data.get("playlist_valid") is True
        error=data.get("https_error")
        observe(index,round(clock()-opened,3),status,valid,error)
        if status==200 and valid and error is None:
            return "PLAYLIST_READY"
        if status!=404 or error is not None:
            return "PUBLICATION_OTHER_RESPONSE"
    return "PLAYLIST_STILL_404"

def playlist_server_label(host):
    if isinstance(host,str) and re.fullmatch(r"(?:[a-z0-9-]{1,30}\.)?livestreaming\.io\.mi\.com",host):
        return host
    return "OTHER_OR_UNAVAILABLE"

def event(kind, slot, mode, **metrics):
    # All callers supply fixed/numeric telemetry only. Never include URL,
    # raw stderr, envelope, camera ID, frame bytes, or image fingerprint.
    print("HLS_SESSION_TRIAL " + json.dumps(dict(event=kind,slot=slot,mode=mode,
          utc=int(time.time()),**metrics),separators=(",",":")),flush=True)

def auth_request(data,key):
    try:
        if not isinstance(data,dict) or set(data)!={"revision","envelope","expected_device_id"}:
            raise ValueError()
        rev,did=data["revision"],data["expected_device_id"]
        if type(rev) is not int or rev<1 or not isinstance(did,str) or not re.fullmatch(r"[0-9]{1,24}",did):
            raise ValueError()
        payload=json.loads(unseal(data["envelope"],key,SESSION_SCOPE,rev))
        if payload.get("region")!="sg" or payload["obtained_at"]+payload["expires_in"]<=int(time.time()):
            raise ValueError()
        scope=hashlib.sha256(json.dumps([did,rev,payload],sort_keys=True,separators=(",",":")).encode()).digest()
        return payload,did,rev,scope
    except Exception:
        raise ValueError("SESSION_OR_ID_REJECTED") from None

def response(rev,status="CAPTURE_BUSY",jpeg=None):
    result=dict(status=status,revision=rev,monitoring_enabled=False,fresh_frame_verified=False)
    if jpeg is not None:
        result.update(jpeg_bytes=len(jpeg),fingerprint=hashlib.sha256(jpeg).hexdigest()[:16])
    return result

class Trial:
    def __init__(self):
        self.mutex=threading.Lock()
        self.current=None
        self.blocked=False
        self.cancel=threading.Event()
        self.worker=None
        self.scheduled_seen_at=0.0
        self.manual_consumed=False

    def request(self,data,key):
        payload,did,rev,scope=auth_request(data,key)
        now=time.time()
        with self.mutex:
            record=self.current
            if self.blocked or self.cancel.is_set():
                return response(rev)
            if record is not None and now < record["end"]:
                if record["scope"]!=scope:
                    return response(rev)
                decoder=record.get("decoder")
                frame=decoder.latest(max_age=STALE_SECONDS,require_live=True) if decoder is not None else None
                if frame is not None and 4<=len(frame.jpeg)<=1000000:
                    event("SAMPLE",record["slot"],record["mode"],status="FRESH",age_seconds=round(frame.age(),3),
                          frame_sequence=frame.sequence, frame_pts_seconds=round(frame.pts,3))
                    return response(rev,"JPEG_DECODED",frame.jpeg)
                event("SAMPLE",record["slot"],record["mode"],status=(
                    "BASELINE_CLOSED_REQUIRES_NEW_START" if record["mode"]=="BASELINE" else
                    "STALE_OR_NOT_READY"))
                return response(rev)
            deadline=on_demand_until(os.environ,now)
            manual=deadline is not None
            if self.manual_consumed or (manual and self.worker is not None and self.worker.is_alive()):
                return response(rev)
            slot=int(now//300) if manual else safe_slot(now)
            if slot is not None and now-self.scheduled_seen_at<20:
                event("MISSED_SLOT",slot,arm(slot),status="RECENT_SCHEDULE_REQUEST")
                return response(rev)
            if slot is None:
                event("MISSED_SLOT",int(now//300),arm(int(now//300)),status="UNSAFE_WINDOW")
                return response(rev)
            if not CAPTURE_LOCK.acquire(blocking=False):
                event("MISSED_SLOT",slot,arm(slot),status="CAPTURE_BUSY")
                return response(rev)
            end=deadline if manual else min(TRIAL_END,slot*300+END_PHASE)
            if end-now < HOLD_SECONDS+50:
                CAPTURE_LOCK.release()
                event("MISSED_SLOT",slot,arm(slot),status="INSUFFICIENT_SAFE_TIME")
                return response(rev)
            record=dict(slot=slot,mode=arm(slot),scope=scope,end=end,decoder=None,baseline_meta=None,baseline_clean=False,manual=manual,paired_state_probe=manual)
            self.current=record
            if manual:
                self.manual_consumed=True
            try:
                self.worker=threading.Thread(target=self._own,args=(record,payload,did),daemon=False,
                    name="hls-session-trial")
                event("ADMITTED",slot,record["mode"])
                self.worker.start()
            except Exception:
                self.current=None
                CAPTURE_LOCK.release()
                raise ValueError("TRIAL_WORKER_UNAVAILABLE") from None
            worker=self.worker
        # Cold one-frame control behaves like original manual frame-check:
        # return a decoded frame receipt only after confirmed clean completion.
        if record["mode"]=="BASELINE":
            worker.join(timeout=45)
            with self.mutex:
                if record["baseline_clean"] and record["baseline_meta"]:
                    return dict(response(rev,"JPEG_DECODED"),**record["baseline_meta"])
        # The original client has no asynchronous status enum; a reuse owner
        # reports CAPTURE_BUSY while starting. Later samples may return fresh.
        return response(rev)

    def sample_only(self,data,key):
        """Read the owner's volatile slot; cannot admit work or contact Xiaomi."""
        _,_,rev,scope=auth_request(data,key)
        with self.mutex:
            record=self.current
            if (self.blocked or self.cancel.is_set() or record is None or
                time.time()>=record["end"] or record["scope"]!=scope):
                return response(rev,"NO_ACTIVE_SESSION")
            if record.get("startup_failed"):
                return response(rev,"STARTUP_FAILED")
            decoder=record.get("decoder")
            if decoder is None:
                return response(rev,"NOT_READY")
            frame=decoder.latest(max_age=STALE_SECONDS,require_live=True)
            if frame is None or not 4<=len(frame.jpeg)<=1000000:
                return response(rev,"STALE_OR_NOT_READY")
            return dict(response(rev,"FRESH_FRAME"),frame_age_seconds=round(frame.age(),3),
                        frame_sequence=frame.sequence,frame_pts_seconds=round(frame.pts,3))

    def _own(self,record,payload,did):
        started=time.monotonic()
        slot,mode=record["slot"],record["mode"]
        attempt=0
        first_success=False
        first_attempt_success=False
        starts=0
        uncertain=False
        limit=2 if record.get("paired_state_probe") else (MANUAL_MAX_ATTEMPTS if record.get("manual") and mode=="REUSE" else 1)
        try:
            while not self.cancel.is_set() and attempt<limit:
                attempt+=1
                result=self._attempt(record,payload,did,attempt)
                if result["start_requests"]:
                    if starts==0:
                        first_attempt_success=result["first_frame_success"]
                    starts+=result["start_requests"]
                first_success |= result["first_frame_success"]
                if not result["first_frame_success"]:
                    with self.mutex:
                        record["startup_failed"]=True
                    event("STARTUP_FAILED",slot,mode,attempt=attempt,
                          status=result.get("reason","START_OR_DECODER_FAILED"))
                cleanup=result["cleanup"]
                if mode=="BASELINE" and cleanup=="STOP_CONFIRMED" and result["first_frame_success"]:
                    with self.mutex:
                        record["baseline_clean"]=True
                if cleanup not in ("STOP_CONFIRMED","NOT_NEEDED"):
                    uncertain=True
                event("ATTEMPT",slot,mode,attempt=attempt,**result)
                if record.get("paired_state_probe"):
                    event("PRE_RESET_TRIAL_COMPLETE",slot,mode,status=result["reason"])
                    break
                # Retry only startup 404, only after a verified stop.
                # A first frame ends all retries even if the subsequent hold fails.
                if (attempt>=limit or first_success or uncertain or
                    cleanup!="STOP_CONFIRMED" or
                    result.get("reason")!="HTTP_404_BEFORE_FIRST_FRAME" or
                    result.get("initial_playlist_status")!=404 or
                    record["end"]-time.time()<HOLD_SECONDS+MANUAL_BACKOFF_SECONDS+82):
                    break
                event("BACKOFF",slot,mode,seconds=MANUAL_BACKOFF_SECONDS,next_attempt=attempt+1)
                if self.cancel.wait(MANUAL_BACKOFF_SECONDS):
                    break
        except Exception:
            with self.mutex:
                record["startup_failed"]=True
            event("OWNER_ERROR",slot,mode,status="INTERNAL_FAILURE")
            uncertain=True
        finally:
            with self.mutex:
                record["decoder"]=None
                self.blocked |= uncertain
            CAPTURE_LOCK.release()
            event("COMPLETE",slot,mode,attempts=attempt,start_requests=starts,
                  first_attempt_success=first_attempt_success,eventual_success=first_success,
                  cleanup_uncertain=uncertain,elapsed_seconds=round(time.monotonic()-started,3),
                  next_retry="NONE")

    def _attempt(self,record,payload,did,attempt):
        result=dict(start_requests=0,first_frame_success=False,first_frame_seconds=None,
                    initial_playlist_status=None,initial_playlist_valid=False,
                    start_call_seconds=None,advancing_wall_seconds=0.0,
                    media_pts_span_seconds=0.0,continuity_pass=False,cleanup="NOT_NEEDED",
                    reason="NOT_RUN")
        auth=AuthData.load(payload)
        profile=SimpleNamespace(require_auth=lambda:auth)
        with TransportSession(profile,did,video_attribute=2,region="sg",timeout=8) as session:
            api=CloudApi(session)
            decoder=None
            origin=None
            try:
                devices,dids=candidate_inventory(api)
                device=devices.get(did,{})
                if did not in dids or device.get("model")!=TARGET_MODEL or device.get("name")!=TARGET_NAME:
                    result["reason"]="TARGET_IDENTITY_MISMATCH";return result
                if device.get("online") is not True:
                    result["reason"]="TARGET_OFFLINE";return result
                if self.cancel.is_set() or record["end"]-time.time()<45:
                    result["reason"]="SAFE_WINDOW_EXPIRED";return result
                session.identity_pinned=True
                paired=record.get("paired_state_probe",False)
                if paired:
                    session.prestart_status_read_enabled=True
                    session.active_status_read_enabled=True
                    session.paired_followup_enabled=True
                    t_state=time.monotonic()
                    result["pre_state"]=_read_stream_status(session,did)
                    result["pre_state_ms"]=round((time.monotonic()-t_state)*1000)
                    if result["pre_state"]!="AVAILABLE":
                        result["reason"]="PRESTART_STATE_NOT_AVAILABLE"
                        return result
                if paired:
                    session.pre_reset_enabled=True
                    reset=api.call_action(did,7,2,[])
                    session.pre_reset_confirmed=_stop_valid(reset,did)
                    event("PRE_RESET_RESULT",record["slot"],record["mode"],attempt=attempt,
                          status="STOP_CONFIRMED" if session.pre_reset_confirmed else "STOP_REJECTED")
                    if not session.pre_reset_confirmed or self.cancel.is_set():
                        result["reason"]="PRE_RESET_NOT_CONFIRMED"
                        return result
                issued=time.monotonic()
                if paired and attempt==1:
                    record["started_mono"]=issued
                if paired and attempt==2:
                    event("RECONNECT_START",record["slot"],record["mode"],attempt=attempt,
                          since_initial_start_s=round(issued-record["started_mono"],3))
                result["start_requests"]=1
                stream=api.call_action(did,7,1,[2])
                result["start_call_seconds"]=round(time.monotonic()-issued,3)
                received=time.time()
                url,provisioning=inspect_provisioning(stream,did,received_at=received,now=time.time())
                if url is None:
                    result["reason"]="PROVISIONING_REJECTED";return result
                if self.cancel.is_set():
                    result["reason"]="CANCELLED";return result
                # Both trial arms use the same verified Render-local adapter.
                # Every upstream resource is TLS-verified; no external relay,
                # raw URLs in logs, or additional Xiaomi START is introduced.
                host=urlsplit(url).hostname
                if paired:
                    result["playlist_server"]=playlist_server_label(host)
                origin=SecureHLSOrigin(url,allowed_hosts={host},
                    allow_host=lambda h:h=="livestreaming.io.mi.com" or
                          h.endswith(".livestreaming.io.mi.com"),timeout=8,max_workers=3)
                origin.__enter__()
                ttl=provisioning.get("expiration_remaining_s")
                # Never use the session beyond provider TTL or the scheduled-capture margin.
                stop_at=time.monotonic()+max(0,record["end"]-time.time()-32)
                if type(ttl) is int:
                    stop_at=min(stop_at,time.monotonic()+max(0,ttl-GUARD_SECONDS-(time.time()-received)))
                if stop_at-time.monotonic()<5:
                    result["reason"]="EXPIRY_GUARD";return result
                if paired:
                    def observe(index, elapsed, status, valid, error):
                        event("PUBLICATION_PROBE",record["slot"],record["mode"],attempt=attempt,
                              probe=index,elapsed_seconds=elapsed,http_status=status,
                              playlist_valid=valid,probe_error=error)
                    publication=wait_for_publication(url,get=direct_playlist_get,clock=time.monotonic,
                          cancel=self.cancel,deadline=stop_at,observe=observe)
                    event("PUBLICATION_RESULT",record["slot"],record["mode"],attempt=attempt,
                          status=publication,playlist_server=result.get("playlist_server"))
                    if publication!="PLAYLIST_READY":
                        result["reason"]=publication
                        return result
                decoder=PersistentHLSDecoder(ffmpeg=imageio_ffmpeg.get_ffmpeg_exe(),
                    stale_after=STALE_SECONDS,network_timeout=10,max_frame_bytes=1000000,
                    allow_local_test=True)
                # Only the in-process adapter, not request input, supplies loopback URL.
                decoder_start=time.monotonic()
                decoder.start(origin.url)
                if record["mode"]=="REUSE":
                    with self.mutex:
                        record["decoder"]=decoder
                first=None
                first_deadline=min(time.monotonic()+30,stop_at)
                while not self.cancel.is_set() and time.monotonic()<first_deadline:
                    first=decoder.latest()
                    if first is not None or decoder.summary()["reason"]:
                        break
                    self.cancel.wait(.1)
                if paired:
                    # This is the actual provider GET issued by the existing TLS origin.
                    # Reading metadata does not request another playlist or START.
                    last=origin.summary()
                    direct_status=last.get("initial_manifest_http_status")
                    first_result_ms=round((time.monotonic()-issued)*1000)
                    t_state=time.monotonic()
                    result["active_state"]=_read_stream_status(session,did)
                    result["active_state_ms"]=round((time.monotonic()-t_state)*1000)
                    event("PAIRED_STARTUP",record["slot"],record["mode"],attempt=attempt,
                          playlist_server=result["playlist_server"],pre_state=result["pre_state"],
                          active_state=result["active_state"],first_manifest_http_status=direct_status,
                          first_result_ms=first_result_ms,active_state_ms=result["active_state_ms"],
                          manifest_cache_age_s=last.get("initial_manifest_cache_age_s"),
                          manifest_cache_disposition=last.get("initial_manifest_cache_disposition","UNKNOWN"),
                          first_frame_seen=first is not None)
                if first is None:
                    summary=decoder.summary()
                    result.update({k:summary[k] for k in (
                        "http_404_diagnostic_lines_before_first_frame",
                        "http_404_diagnostic_lines_after_first_frame")})
                    result["reason"]=summary["reason"] or ("CANCELLED" if self.cancel.is_set() else "FIRST_FRAME_TIMEOUT")
                    result["first_frame_success"]=summary["first_frame_success"]
                    if summary["first_frame_seconds"] is not None:
                        result["first_frame_seconds"]=round(decoder_start-issued+summary["first_frame_seconds"],3)
                else:
                    result.update(first_frame_success=True,first_frame_seconds=round(first.received_at-issued,3))
                    event("FIRST_FRAME",record["slot"],record["mode"],attempt=attempt,
                          first_frame_seconds=result["first_frame_seconds"])
                    if paired and attempt==2:
                        cutoff=min(time.monotonic()+12,stop_at)
                        last_seq=0
                        prior=record.get("prior_camera_clock")
                        stamps=[]
                        last_sample_at=0
                        first_confirmed=None
                        while not self.cancel.is_set() and time.monotonic()<cutoff:
                            frame=decoder.latest(max_age=STALE_SECONDS,require_live=True)
                            if (frame is not None and frame.sequence>last_seq and frame.sequence>first.sequence
                                    and frame.pts>first.pts and time.monotonic()-last_sample_at>=1):
                                last_seq=frame.sequence
                                last_sample_at=time.monotonic()
                                stamp=read_trial_camera_clock(frame)
                                if (stamp is not None and (prior is None or stamp>prior)
                                        and (not stamps or stamp>stamps[-1])):
                                    if not stamps:first_confirmed=frame.received_at
                                    stamps.append(stamp)
                                    if len(stamps)>=2:break
                            self.cancel.wait(.2)
                        status=("CAMERA_CLOCK_ADVANCING" if len(stamps)>=2 and prior is not None
                                else "CAMERA_CLOCK_INCONCLUSIVE")
                        event("RECONNECT_EVIDENCE",record["slot"],record["mode"],attempt=attempt,
                              status=status,clock_samples=len(stamps),prior_clock_readable=prior is not None,
                              since_initial_first_s=round(first.received_at-record["initial_first_mono"],3),
                              since_initial_start_s=round(first.received_at-record["started_mono"],3),
                              confirmed_since_initial_first_s=(round(time.monotonic()-record["initial_first_mono"],3)
                                                               if status=="CAMERA_CLOCK_ADVANCING" else None))
                        result["reason"]=status
                        return result
                    if paired:
                        record["initial_first_mono"]=first.received_at
                        record["prior_camera_clock"]=read_trial_camera_clock(first)
                    if record["mode"]=="BASELINE":
                        result["reason"]="ONE_FRAME_DECODED"
                        if 4<=len(first.jpeg)<=1000000:
                            with self.mutex:
                                record["baseline_meta"]={"jpeg_bytes":len(first.jpeg),
                                    "fingerprint":hashlib.sha256(first.jpeg).hexdigest()[:16]}
                        return result
                    target=first.received_at+HOLD_SECONDS
                    next_probe=first.received_at+10
                    recorded_advancing_state=False
                    while not self.cancel.is_set() and time.monotonic()<min(target,stop_at):
                        frame=decoder.latest()
                        if frame is None: break
                        now=time.monotonic()
                        if now>=next_probe:
                            fresh=decoder.latest(max_age=STALE_SECONDS,require_live=True)
                            event("PROBE",record["slot"],record["mode"],attempt=attempt,
                                  status="FRESH" if fresh else "STALE_OR_BUFFERED",
                                  frame_sequence=fresh.sequence if fresh else None,
                                  frame_pts_seconds=round(fresh.pts,3) if fresh else None,
                                  since_first_seconds=round(now-first.received_at,3))
                            if paired and fresh is not None and now-first.received_at>=260:
                                clock_value=read_trial_camera_clock(fresh)
                                if clock_value is not None and (record.get("prior_camera_clock") is None or
                                        clock_value>record["prior_camera_clock"]):
                                    record["prior_camera_clock"]=clock_value
                            if (paired and not recorded_advancing_state and fresh is not None and
                                fresh.sequence>first.sequence and fresh.pts>first.pts):
                                recorded_advancing_state=True
                                state=_read_stream_status(session,did)
                                event("PAIRED_ADVANCING",record["slot"],record["mode"],attempt=attempt,
                                      active_state=state,frame_sequence=fresh.sequence,
                                      frame_pts_seconds=round(fresh.pts,3),
                                      since_first_seconds=round(now-first.received_at,3))
                            next_probe+=10
                        self.cancel.wait(.2)
                    summary=decoder.summary()
                    result.update({k:summary[k] for k in ("advancing_wall_seconds","media_pts_span_seconds",
                        "max_advancing_gap_seconds","post_first_wall_seconds","decoded_frames","advancing_frames",
                        "settled_advancing_wall_seconds","settled_media_pts_span_seconds",
                        "http_404_diagnostic_lines_before_first_frame","http_404_diagnostic_lines_after_first_frame")})
                    ratio=(summary["settled_media_pts_span_seconds"]/max(.001,summary["settled_advancing_wall_seconds"]))
                    passed=(time.monotonic()>=target and summary["fresh_frame_available"] and
                            summary["settled_advancing_wall_seconds"]>=HOLD_SECONDS-STALE_SECONDS and
                            .60<=ratio<=1.60 and summary["max_advancing_gap_seconds"]<=STALE_SECONDS)
                    result.update(continuity_pass=bool(passed),
                        reason="CONTINUITY_PASS" if passed else
                        summary["reason"] or ("CANCELLED" if self.cancel.is_set() else "SAFE_WINDOW_OR_BUFFERED"))
            except Exception:
                result["reason"]="START_OR_DECODER_FAILED"
            finally:
                # Close decoder before STOP, then release the shared capture lock.
                if decoder is not None:
                    try:
                        decoder.close()
                        if decoder.summary()["decoder_alive"]:
                            result["reason"]="DECODER_CLOSE_FAILED"
                    except Exception:
                        result["reason"]="DECODER_CLOSE_FAILED"
                if origin is not None:
                    try:
                        origin.__exit__(None,None,None)
                        summary=origin.summary()
                        result["origin"]=summary
                        result["initial_playlist_status"]=summary["initial_manifest_http_status"]
                        result["initial_playlist_valid"]=bool(summary["initial_manifest_http_status"]==200 and summary["manifest_rewrites"]>0)
                        if result["continuity_pass"] and (summary.get("media_sequence_advances",0)<=0 or summary.get("endlist_seen",False)):
                            result["continuity_pass"]=False
                            result["reason"]="MANIFEST_ADVANCEMENT_UNVERIFIED"
                    except Exception:
                        result["reason"]="ORIGIN_CLOSE_FAILED"
                with self.mutex:
                    record["decoder"]=None
                if session.started and session.identity_pinned:
                    try:
                        stopped=api.call_action(did,7,2,[])
                        result["cleanup"]="STOP_CONFIRMED" if _stop_valid(stopped,did) else "STOP_REJECTED"
                    except Exception:
                        result["cleanup"]="STOP_FAILED"
                if record.get("paired_state_probe") and result["cleanup"]=="STOP_CONFIRMED":
                    event("PAIRED_POST_STOP",record["slot"],record["mode"],attempt=attempt,
                          post_state=_read_stream_status(session,did))
                if result["reason"] in ("DECODER_CLOSE_FAILED","ORIGIN_CLOSE_FAILED"):
                    result["cleanup"]="LOCAL_CLOSE_UNCONFIRMED"
        return result

    def yield_to_schedule(self):
        # Normal integrated requests never wait on an active trial by design.
        # If scheduler jitter crosses the safe boundary, abort the trial and
        # allow the original path to run after bounded cleanup; latch off trial.
        with self.mutex:
            self.scheduled_seen_at=time.time()
            worker=self.worker
            if worker is None or not worker.is_alive():
                return
            record=self.current
            self.cancel.set()
            event("SCHEDULE_PREEMPT",record["slot"],record["mode"],status="TRIAL_CANCELLED")
        worker.join(timeout=18)
        if worker.is_alive():
            event("SCHEDULE_PREEMPT",record["slot"],record["mode"],status="CLEANUP_PENDING")

    def shutdown(self):
        self.cancel.set()
        worker=self.worker
        if worker is not None:
            worker.join(timeout=25)

TRIAL=Trial()
