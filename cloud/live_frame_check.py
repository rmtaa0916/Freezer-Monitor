"""Explicit owner-initiated, device-pinned one-frame check. No refresh or image export."""
import hashlib
import json
import os
import re
import subprocess
import threading
import time
from types import SimpleNamespace
from urllib.parse import urlsplit
import imageio_ffmpeg
from mi_home_cli.store import AuthData
from mi_home_cli.core.cloud import CloudApi
from mi_home_cli.core.session import Session
from live_camera_check import ReadOnlySession, candidate_inventory, TARGET_MODEL, TARGET_NAME
from cloud_oauth_bootstrap import SESSION_SCOPE
from session_vault import unseal

CAPTURE_LOCK = threading.Lock()
ACTION = "/app/v2/miotspec/action"

class CaptureSession(ReadOnlySession):
    # Permit one identity-pinned HLS start operation, optional pre-start stop
    # (when explicitly enabled), and one best-effort stop cleanup after start.
    def __init__(self,profile,did,**kwargs):
        super().__init__(profile,**kwargs)
        self.did=did
        self.identity_pinned=False
        self.started=False
        self.pre_stop_attempted=False
        self.pre_stop_confirmed=False
        self.cleanup_stop_attempted=False
    def _request(self,method,path,**kwargs):
        if path!=ACTION:
            return super()._request(method,path,**kwargs)
        body=kwargs.get("json_body")
        stop={"params":{"did":self.did,"siid":7,"aiid":2,"in":[]}}
        if body==stop:
            if not self.identity_pinned or method!="POST":
                raise ValueError("ACTION_NOT_ALLOWED")
            if not self.started:
                if self.pre_stop_attempted:
                    raise ValueError("ACTION_NOT_ALLOWED")
                self.pre_stop_attempted=True
            else:
                if self.cleanup_stop_attempted:
                    raise ValueError("ACTION_NOT_ALLOWED")
                self.cleanup_stop_attempted=True
            kwargs["retry_on_401"]=False
            return Session._request(self,method,path,**kwargs)
        if self.started or method!="POST" or body!={"params":{"did":self.did,"siid":7,"aiid":1,"in":[2]}}:
            raise ValueError("ACTION_NOT_ALLOWED")
        if self.pre_stop_attempted and not self.pre_stop_confirmed:
            raise ValueError("ACTION_NOT_ALLOWED")
        self.started=True
        kwargs["retry_on_401"]=False
        return Session._request(self,method,path,**kwargs)

def _stop_result_valid(result,did):
    return (isinstance(result,dict) and type(result.get("code")) is int and result["code"]==0
            and result.get("out",[])==[] and str(result.get("did",did))==did
            and ("siid" not in result or (type(result["siid"]) is int and result["siid"]==7))
            and ("aiid" not in result or (type(result["aiid"]) is int and result["aiid"]==2)))

def trusted_hls(result):
    if not isinstance(result,dict) or type(result.get("code")) is not int or result["code"]!=0:
        raise ValueError("STREAM_ACTION_REJECTED")
    values=result.get("out")
    if not isinstance(values,list):
        raise ValueError("NO_HLS_ADDRESS")
    candidates=set()
    for v in values:
        if not isinstance(v,str) or len(v)>4096 or any(ord(c)<=32 or ord(c)==127 for c in v):
            continue
        try:
            u=urlsplit(v)
            host=u.hostname or ""
            if (u.scheme=="https" and (host=="livestreaming.io.mi.com" or host.endswith(".livestreaming.io.mi.com"))
                and u.username is None and u.password is None and u.port in (None,443)
                and u.path.endswith(".m3u8") and not u.fragment):
                candidates.add(v)
        except ValueError:
            continue
    if len(candidates)!=1:
        raise ValueError("NO_UNIQUE_HLS_ADDRESS")
    return candidates.pop()

class FrameDecodeError(ValueError):
    def __init__(self,reason,stage=None):
        super().__init__("FRAME_DECODE_FAILED")
        self.reason=reason
        self.stage=stage

def decoder_404_stage(stderr):
    """Classify which HLS resource returned 404 without retaining signed URLs."""
    s=(stderr or b"").lower()
    if b"404 not found" not in s:
        return None
    if re.search(rb"\.(?:ts|m4s|mp4|aac)(?:[?'\s\"]|$)",s):
        return "MEDIA_SEGMENT"
    if re.search(rb"\.(?:key|bin)(?:[?'\s\"]|$)",s) or b"ext-x-key" in s:
        return "ENCRYPTION_KEY"
    if b".m3u8" in s:
        return "VARIANT_PLAYLIST" if (b"variant" in s or b"subplaylist" in s or b"failed to reload playlist" in s) else "PLAYLIST"
    return "UNKNOWN"

def decoder_reason(stderr):
    s=(stderr or b"").lower()
    # Return only fixed labels; raw stderr can contain signed stream URLs.
    for marker,reason in ((b"429","UPSTREAM_RATE_LIMIT"),(b"403 forbidden","UPSTREAM_ACCESS_REJECTED"),
        (b"401 unauthorized","UPSTREAM_ACCESS_REJECTED"),(b"404 not found","UPSTREAM_NOT_FOUND"),
        (b"503 service unavailable","UPSTREAM_UNAVAILABLE"),(b"502 bad gateway","UPSTREAM_UNAVAILABLE"),
        (b"timed out","UPSTREAM_TIMEOUT"),(b"connection refused","UPSTREAM_CONNECTION_FAILED"),
        (b"protocol not on whitelist","PROTOCOL_BLOCKED"),(b"invalid data","STREAM_FORMAT_INVALID"),
        (b"could not find codec parameters","STREAM_PROBE_FAILED")):
        if marker in s:return reason
    return "FFMPEG_NONZERO_EXIT"

def extract_jpeg(url,runner=subprocess.run,calibration=False):
    # Only provider-issued HTTPS HLS. No arbitrary URL from HTTP request.
    args=[imageio_ffmpeg.get_ffmpeg_exe(),"-nostdin","-hide_banner","-loglevel","error",
          "-protocol_whitelist","https,tls,tcp,crypto","-rw_timeout","10000000",
          "-threads","1","-i",url,"-an","-sn","-dn","-frames:v","1",
          "-vf", "scale=min(iw\\,1920):-2" if calibration else "scale=640:-2",
          "-threads","1","-f","image2pipe","-vcodec","mjpeg"]
    if calibration:
        args.extend(["-q:v","2"])
    args.append("pipe:1")
    try:
        r=runner(args,capture_output=True,timeout=30,check=False)
    except subprocess.TimeoutExpired:
        raise FrameDecodeError("DECODER_TIMEOUT") from None
    except OSError:
        raise FrameDecodeError("DECODER_START_FAILED") from None
    frame=r.stdout
    if r.returncode!=0:
        stderr=getattr(r,"stderr",b"")
        reason=decoder_reason(stderr)
        raise FrameDecodeError(reason,decoder_404_stage(stderr) if reason=="UPSTREAM_NOT_FOUND" else None)
    if not frame:
        raise FrameDecodeError("EMPTY_FRAME")
    if not 4<=len(frame)<=1000000 or not frame.startswith(b"\xff\xd8") or not frame.endswith(b"\xff\xd9"):
        raise FrameDecodeError("JPEG_INVALID")
    return frame

def extract_calibration_jpeg(url):
    return extract_jpeg(url,calibration=True)

def extract_staggered_calibration_frames(url,runner=subprocess.run):
    """Explicit experimental decoder; not selected by the production pipeline."""
    return extract_calibration_frames(url,runner,staggered=True)

def extract_calibration_frames(url,runner=subprocess.run,*,staggered=False):
    """At most three JPEGs from a single provider-issued HLS stream."""
    args=[imageio_ffmpeg.get_ffmpeg_exe(),"-nostdin","-hide_banner","-loglevel","info",
          "-protocol_whitelist","https,tls,tcp,crypto","-rw_timeout","10000000",
          "-threads","1","-i",url,"-an","-sn","-dn","-frames:v","3",
          "-vf", "fps=1,scale=min(iw\\,1920):-2",
          "-threads","1","-f","image2pipe","-vcodec","mjpeg","-q:v","2","pipe:1"]
    if staggered is True:
        from staggered_sampling_shadow import FILTER
        args[args.index("-vf")+1]=FILTER+r",scale=min(iw\,1920):-2"
        args[args.index("-threads",args.index("-vf")):args.index("-threads",args.index("-vf"))]=["-fps_mode","passthrough"]
    elif staggered is not False:
        raise ValueError("SAMPLING_MODE_INVALID")
    from stream_source_metadata import log_capture_metadata
    started=time.monotonic()
    try:
        r=runner(args,capture_output=True,timeout=30,check=False)
    except subprocess.TimeoutExpired:
        raise FrameDecodeError("DECODER_TIMEOUT") from None
    except OSError:
        raise FrameDecodeError("DECODER_START_FAILED") from None
    if r.returncode!=0:
        stderr=getattr(r,"stderr",b"")
        reason=decoder_reason(stderr)
        raise FrameDecodeError(reason,decoder_404_stage(stderr) if reason=="UPSTREAM_NOT_FOUND" else None)
    raw=r.stdout
    if not raw:
        raise FrameDecodeError("EMPTY_FRAME")
    if len(raw)>3000000:
        raise FrameDecodeError("JPEG_INVALID")
    frames=[]
    # FFmpeg's MJPEG image2pipe emits concatenated JPEGs, no wrapper.
    # Reject a malformed/truncated sequence rather than guess boundaries.
    while raw:
        if not raw.startswith(b"\xff\xd8") or len(frames)>=3:
            raise FrameDecodeError("JPEG_INVALID")
        end=raw.find(b"\xff\xd9",2)
        if end<2 or end+2>1000000:
            raise FrameDecodeError("JPEG_INVALID")
        frames.append(raw[:end+2])
        raw=raw[end+2:]
    try:
        log_capture_metadata(getattr(r,"stderr",b""),(time.monotonic()-started)*1000)
    except Exception:
        pass  # Telemetry cannot change an otherwise successful capture.
    if staggered:
        from staggered_sampling_shadow import observed_pts
        times=observed_pts(getattr(r,"stderr",b""))
        if len(times)!=len(frames) or not times or times[0]!=0 or any(b<=a for a,b in zip(times,times[1:])):
            raise FrameDecodeError("JPEG_INVALID")
        if len(times)>=2 and not .36<=times[1]<=.65:
            raise FrameDecodeError("JPEG_INVALID")
        if len(times)==3 and not 1.72<=times[2]<=2.05:
            raise FrameDecodeError("JPEG_INVALID")
        print("CAPTURE_STAGGERED_PTS "+",".join(str(round(t,4)) for t in times),flush=True)
    return tuple(frames)

def extract_frame(url,runner=subprocess.run):
    frame=extract_jpeg(url,runner)
    return {"jpeg_bytes":len(frame),"fingerprint":hashlib.sha256(frame).hexdigest()[:16]}

def capture(payload,did,decoder=extract_frame):
    auth=AuthData.load(payload)
    profile=SimpleNamespace(require_auth=lambda:auth)
    with CaptureSession(profile,did,region="sg",timeout=12) as session:
        api=CloudApi(session)
        devices,dids=candidate_inventory(api)
        device=devices.get(did,{})
        if did not in dids or device.get("model")!=TARGET_MODEL or device.get("name")!=TARGET_NAME:
            raise ValueError("TARGET_IDENTITY_MISMATCH")
        if device.get("online") is not True:
            raise ValueError("TARGET_OFFLINE")
        session.identity_pinned=True
        if os.environ.get("FREEZER_HLS_STOP_BEFORE_START")=="1":
            stopped=api.call_action(did,7,2,[])
            if not _stop_result_valid(stopped,did):
                raise ValueError("STREAM_ACTION_REJECTED")
            session.pre_stop_confirmed=True
            print("CAPTURE_PRE_STOP=STOP_CONFIRMED",flush=True)
        start_called=False
        try:
            start_called=True
            result=api.call_action(did,7,1,[2])
            if not isinstance(result,dict) or str(result.get("did",did))!=did:
                raise ValueError("TARGET_IDENTITY_MISMATCH")
            return decoder(trusted_hls(result))
        finally:
            if start_called:
                try:
                    cleaned=api.call_action(did,7,2,[])
                    status="STOP_CONFIRMED" if _stop_result_valid(cleaned,did) else "STOP_REJECTED"
                except Exception:
                    status="STOP_FAILED"
                print("CAPTURE_STREAM_CLEANUP="+status,flush=True)

def capture_with_playlist_readiness(payload, did):
    # Experimental manual endpoint only. The integrated HA and direct advisory paths
    # are deliberately unchanged. capture() owns identity pinning, START and STOP.
    from hls_startup_experiment import ReadinessError, get_playlist_prefix, wait_for_playlist

    mode = os.environ.get("FREEZER_DIRECT_HLS_READINESS_EXPERIMENT")
    revalidate = mode == "revalidate"
    arm = "REVALIDATE" if revalidate else "STANDARD"

    def observe(*, attempt, http_status, elapsed_ms, age):
        age_value = "UNKNOWN" if age is None else str(age)
        print(f"HLS_READINESS arm={arm} attempt={attempt} http={http_status} offset_ms={elapsed_ms} age={age_value}", flush=True)

    def decode_when_ready(url):
        try:
            wait_for_playlist(url, probe=lambda exact, timeout: get_playlist_prefix(
                exact, timeout, revalidate=revalidate), observe=observe)
        except ReadinessError as err:
            raise FrameDecodeError(err.reason, "TOP_LEVEL_PLAYLIST") from None
        start = time.monotonic()
        try:
            return extract_frame(url)
        finally:
            print(f"HLS_DECODER elapsed_ms={round((time.monotonic()-start)*1000)}", flush=True)

    return capture(payload, did, decoder=decode_when_ready)


def check_frame(data,key,probe=capture,now=None):
    try:
        if not isinstance(data,dict) or set(data)!={"revision","envelope","expected_device_id"}:
            raise ValueError()
        rev=data["revision"]
        did=data["expected_device_id"]
        if type(rev) is not int or rev<1 or not isinstance(did,str) or not re.fullmatch(r"[0-9]{1,24}",did):
            raise ValueError()
        payload=json.loads(unseal(data["envelope"],key,SESSION_SCOPE,rev))
        now=int(time.time()) if now is None else now
        if payload.get("region")!="sg" or payload["obtained_at"]+payload["expires_in"]<=now:
            raise ValueError()
    except Exception:
        raise ValueError("SESSION_OR_ID_REJECTED") from None
    if not CAPTURE_LOCK.acquire(blocking=False):
        return {"status":"CAPTURE_BUSY","revision":rev,"monitoring_enabled":False,"fresh_frame_verified":False}
    try:
        runner = capture_with_playlist_readiness if (
            probe is capture and os.environ.get("FREEZER_DIRECT_HLS_READINESS_EXPERIMENT") in ("standard", "revalidate")
        ) else probe
        result=runner(payload,did)
        return {"status":"JPEG_DECODED","revision":rev,"jpeg_bytes":result["jpeg_bytes"],
                "fingerprint":result["fingerprint"],"monitoring_enabled":False,"fresh_frame_verified":False}
    except FrameDecodeError as e:
        suffix=" stage="+e.stage if e.stage else ""
        print("FRAME_DECODER_DIAGNOSTIC="+e.reason+suffix,flush=True)
        return {"status":"FRAME_DECODE_FAILED","decoder_reason":e.reason,"revision":rev,
                "monitoring_enabled":False,"fresh_frame_verified":False}
    except ValueError as e:
        allowed={"TARGET_IDENTITY_MISMATCH","TARGET_OFFLINE","STREAM_ACTION_REJECTED","NO_HLS_ADDRESS","NO_UNIQUE_HLS_ADDRESS","FRAME_DECODE_FAILED"}
        status=str(e) if str(e) in allowed else "CAPTURE_FAILED"
        return {"status":status,"revision":rev,"monitoring_enabled":False,"fresh_frame_verified":False}
    except Exception:
        return {"status":"CAPTURE_FAILED","revision":rev,"monitoring_enabled":False,"fresh_frame_verified":False}
    finally:
        CAPTURE_LOCK.release()
