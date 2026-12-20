"""Explicit owner-initiated, device-pinned one-frame check. No refresh or image export."""
import hashlib
import json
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
    # Permit exactly one known HLS start operation, only after device identity pin.
    def __init__(self,profile,did,*,video_attribute=2,**kwargs):
        if type(video_attribute) is not int or video_attribute not in (1,2):
            raise ValueError('STREAM_ATTRIBUTE_REJECTED')
        super().__init__(profile,**kwargs)
        self.did=did
        self.video_attribute=video_attribute
        self.started=False
        self.identity_pinned=False
        self.cleanup_stop_attempted=False
    def _request(self,method,path,**kwargs):
        if path!=ACTION:
            return super()._request(method,path,**kwargs)
        body=kwargs.get('json_body')
        if body=={"params":{"did":self.did,"siid":7,"aiid":2,"in":[]}}:
            if method!="POST" or not self.identity_pinned or not self.started or self.cleanup_stop_attempted:
                raise ValueError("ACTION_NOT_ALLOWED")
            self.cleanup_stop_attempted=True
            kwargs["retry_on_401"]=False
            return Session._request(self,method,path,**kwargs)
        params=body.get('params') if isinstance(body,dict) else None
        values=params.get('in') if isinstance(params,dict) else None
        if (type(values) is not list or len(values)!=1 or type(values[0]) is not int or
            self.started or method!="POST" or body!={"params":{"did":self.did,"siid":7,"aiid":1,"in":[self.video_attribute]}}):
            raise ValueError("ACTION_NOT_ALLOWED")
        self.started=True
        kwargs["retry_on_401"]=False
        return Session._request(self,method,path,**kwargs)

def trusted_hls(result):
    if not isinstance(result,dict) or type(result.get("code")) is not int or result["code"]!=0:
        raise ValueError("STREAM_ACTION_REJECTED")
    values=result.get("out")
    if not isinstance(values,list):
        raise ValueError("NO_HLS_ADDRESS")
    candidates=set()
    for v in values:
        if not isinstance(v,str) or len(v)>4096 or any(ord(c)<32 for c in v):
            continue
        try:
            u=urlsplit(v)
            host=u.hostname or ""
            if (u.scheme=="https" and (host=="livestreaming.io.mi.com" or host.endswith(".livestreaming.io.mi.com"))
                and not u.username and not u.password and u.port in (None,443)
                and u.path.endswith(".m3u8") and not u.fragment):
                candidates.add(v)
        except ValueError:
            continue
    if len(candidates)!=1:
        raise ValueError("NO_UNIQUE_HLS_ADDRESS")
    return candidates.pop()

class FrameDecodeError(ValueError):
    def __init__(self,reason):
        super().__init__("FRAME_DECODE_FAILED")
        self.reason=reason
        self.cleanup_confirmed=None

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
        raise FrameDecodeError(decoder_reason(getattr(r,"stderr",b"")))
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

# F38: stagger refresh phases while leaving at least one whole second
# between observations for the existing advancing-camera-clock gate.
CLOCK_SAFE_FILTER="setpts=PTS-STARTPTS,select='eq(n,0)+eq(selected_n,1)*gte(t,1.15)+eq(selected_n,2)*gte(t,2.65)',showinfo"

def extract_clock_safe_calibration_frames(url,runner=subprocess.run):
    return extract_calibration_frames(url,runner,clock_safe=True)

def extract_calibration_frames(url,runner=subprocess.run,*,staggered=False,clock_safe=False):
    """At most three JPEGs from a single provider-issued HLS stream."""
    args=[imageio_ffmpeg.get_ffmpeg_exe(),"-nostdin","-hide_banner","-loglevel","info",
          "-protocol_whitelist","https,tls,tcp,crypto","-rw_timeout","10000000",
          "-threads","1","-i",url,"-an","-sn","-dn","-frames:v","3",
          "-vf", "fps=1,scale=min(iw\\,1920):-2",
          "-threads","1","-f","image2pipe","-vcodec","mjpeg","-q:v","2","pipe:1"]
    if type(clock_safe) is not bool or (clock_safe and staggered is not False):
        raise ValueError("SAMPLING_MODE_INVALID")
    if staggered is True or clock_safe:
        from staggered_sampling_shadow import FILTER
        args[args.index("-vf")+1]=(CLOCK_SAFE_FILTER if clock_safe else FILTER)+r",scale=min(iw\,1920):-2"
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
        raise FrameDecodeError(decoder_reason(getattr(r,"stderr",b"")))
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
    if staggered or clock_safe:
        from staggered_sampling_shadow import observed_pts
        times=observed_pts(getattr(r,"stderr",b""))
        if len(times)!=len(frames) or not times or times[0]!=0 or any(b<=a for a,b in zip(times,times[1:])):
            raise FrameDecodeError("JPEG_INVALID")
        second=(1.15,1.4) if clock_safe else (.36,.65)
        third=(2.65,2.9) if clock_safe else (1.72,2.05)
        if len(times)>=2 and not second[0]<=times[1]<=second[1]:
            raise FrameDecodeError("JPEG_INVALID")
        if len(times)==3 and not third[0]<=times[2]<=third[1]:
            raise FrameDecodeError("JPEG_INVALID")
        if clock_safe and any(b-a<1 for a,b in zip(times,times[1:])):
            raise FrameDecodeError("JPEG_INVALID")
        print("CAPTURE_STAGGERED_PTS "+",".join(str(round(t,4)) for t in times),flush=True)
    return tuple(frames)

def extract_frame(url,runner=subprocess.run):
    frame=extract_jpeg(url,runner)
    return {"jpeg_bytes":len(frame),"fingerprint":hashlib.sha256(frame).hexdigest()[:16]}

def capture(payload,did,decoder=extract_frame,*,video_attribute=2):
    if type(video_attribute) is not int or video_attribute not in (1,2):
        raise ValueError('STREAM_ATTRIBUTE_REJECTED')
    auth=AuthData.load(payload)
    profile=SimpleNamespace(require_auth=lambda:auth)
    with CaptureSession(profile,did,video_attribute=video_attribute,region="sg",timeout=12) as session:
        api=CloudApi(session)
        devices,dids=candidate_inventory(api)
        device=devices.get(did,{})
        if did not in dids or device.get("model")!=TARGET_MODEL or device.get("name")!=TARGET_NAME:
            raise ValueError("TARGET_IDENTITY_MISMATCH")
        if device.get("online") is not True:
            raise ValueError("TARGET_OFFLINE")
        from hls_transport_diagnostic import _stop_valid
        session.identity_pinned=True
        decode_error=None
        try:
            result=api.call_action(did,7,1,[video_attribute])
            if not isinstance(result,dict) or str(result.get("did",did))!=did:
                raise ValueError("TARGET_IDENTITY_MISMATCH")
            return decoder(trusted_hls(result))
        except FrameDecodeError as error:
            decode_error=error
            raise
        finally:
            if session.started:
                try:
                    stopped=api.call_action(did,7,2,[])
                    status="STOP_CONFIRMED" if _stop_valid(stopped,did) else "STOP_REJECTED"
                except Exception:
                    status="STOP_FAILED"
                if decode_error is not None:
                    decode_error.cleanup_confirmed=status=="STOP_CONFIRMED"
                print("CAPTURE_STREAM_CLEANUP="+status,flush=True)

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
        if probe is capture:
            from isolated_rtsp_trial import claim, capture_rtsp
            if claim(now):
                probe=capture_rtsp
        result=probe(payload,did)
        return {"status":"JPEG_DECODED","revision":rev,"jpeg_bytes":result["jpeg_bytes"],
                "fingerprint":result["fingerprint"],"monitoring_enabled":False,"fresh_frame_verified":False}
    except FrameDecodeError as e:
        print("FRAME_DECODER_DIAGNOSTIC="+e.reason,flush=True)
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
