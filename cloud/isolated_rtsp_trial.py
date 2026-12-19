"""Finite manual diagnostic. No scheduled capture, persistent images or monitoring writes."""
import hashlib
import ipaddress
import socket
import ssl
import subprocess
import threading
from types import SimpleNamespace
from urllib.parse import urlsplit, urlunsplit
import imageio_ffmpeg
from live_frame_check import ACTION, AuthData, CloudApi, FrameDecodeError, ReadOnlySession, Session
from live_camera_check import TARGET_NAME, TARGET_MODEL, candidate_inventory

START=1797693600
END=START+300
_claim_lock=threading.Lock()
_claimed=False

def claim(now):
    global _claimed
    if type(now) is not int or not START<=now<END:return False
    with _claim_lock:
        if _claimed:return False
        _claimed=True
        return True

class RtspSession(ReadOnlySession):
    def __init__(self,*args,did,**kwargs):
        super().__init__(*args,**kwargs)
        self.did=did
        self.pinned=False
        self.started=False
        self.stopped=False
    def _request(self,method,path,**kwargs):
        if path!=ACTION:return super()._request(method,path,**kwargs)
        if method!="POST" or not self.pinned:raise ValueError("RTSP_ACTION_NOT_ALLOWED")
        data=kwargs.get("json_body")
        if data=={"params":{"did":self.did,"siid":8,"aiid":1,"in":[2]}} and not self.started:
            self.started=True
        elif data=={"params":{"did":self.did,"siid":8,"aiid":2,"in":[]}} and self.started and not self.stopped:
            self.stopped=True
        else:
            raise ValueError("RTSP_ACTION_NOT_ALLOWED")
        kwargs["retry_on_401"]=False
        return Session._request(self,method,path,**kwargs)

def _values(x):
    if isinstance(x,str):yield x
    elif isinstance(x,list):
        for v in x:yield from _values(v)
    elif isinstance(x,dict):
        if "value" in x:yield from _values(x["value"])

def bound_secure_link(result,did):
    if (not isinstance(result,dict) or type(result.get("code")) is not int
        or result["code"]!=0 or str(result.get("did",did))!=did
        or not isinstance(result.get("out"),list)):
        raise FrameDecodeError("RTSP_VENDOR_ACTION_REJECTED")
    choices={v for v in _values(result["out"]) if v.startswith(("rtsp://","rtsps://"))}
    if len(choices)!=1:raise FrameDecodeError("RTSP_LINK_UNAVAILABLE")
    url=choices.pop()
    if len(url)>4096 or any(ord(x)<32 for x in url):raise FrameDecodeError("RTSP_LINK_INVALID")
    try:
        u=urlsplit(url)
        host=u.hostname or ""
        if (not (host.endswith(".mi.com") or host.endswith(".xiaomi.com"))
            or u.port!=443 or not u.path or u.fragment):
            raise ValueError()
        # Keep the returned authority, path and query; allow only verified TLS transport.
        return host,urlunsplit(("rtsps",u.netloc,u.path,u.query,""))
    except ValueError:
        raise FrameDecodeError("RTSP_LINK_INVALID") from None

def decode_verified(host,url):
    try:
        addr={v[4][0] for v in socket.getaddrinfo(host,443,type=socket.SOCK_STREAM)}
        if not addr or not all(ipaddress.ip_address(x).is_global for x in addr):
            raise FrameDecodeError("RTSP_DESTINATION_REJECTED")
        ctx=ssl.create_default_context()
        ctx.minimum_version=ssl.TLSVersion.TLSv1_2
        with socket.create_connection((host,443),timeout=3) as raw:
            with ctx.wrap_socket(raw,server_hostname=host):
                pass
    except OSError:
        raise FrameDecodeError("RTSP_TLS_NOT_VERIFIED") from None
    print("RENDER_RTSP_TLS_VERIFIED",flush=True)
    argv=[imageio_ffmpeg.get_ffmpeg_exe(),"-nostdin","-hide_banner","-loglevel","error",
          "-tls_verify","1","-rtsp_transport","tcp","-protocol_whitelist","rtsps,tls,tcp",
          "-rw_timeout","4500000","-i",url,"-map","0:v:0","-an","-frames:v","1",
          "-f","image2pipe","-vcodec","mjpeg","pipe:1"]
    try:
        run=subprocess.run(argv,capture_output=True,timeout=11)
    except subprocess.TimeoutExpired:
        raise FrameDecodeError("RTSP_DECODER_TIMEOUT") from None
    except OSError:
        raise FrameDecodeError("RTSP_DECODER_UNAVAILABLE") from None
    jpeg=run.stdout
    if run.returncode or not (4<len(jpeg)<=262144 and jpeg.startswith(b"\xff\xd8\xff") and jpeg.endswith(b"\xff\xd9")):
        msg=run.stderr.lower()
        for needle,label in ((b"404","RTSP_NOT_FOUND"),(b"403","RTSP_ACCESS_REJECTED"),
                             (b"401","RTSP_ACCESS_REJECTED"),(b"429","RTSP_RATE_LIMITED"),
                             (b"certificate","RTSP_TLS_NOT_VERIFIED"),(b"option not found","RTSP_TLS_OPTION_UNAVAILABLE")):
            if needle in msg:raise FrameDecodeError(label)
        raise FrameDecodeError("RTSP_NO_FRAME")
    return {"jpeg_bytes":len(jpeg),"fingerprint":hashlib.sha256(jpeg).hexdigest()[:16]}

def capture_rtsp(payload,did):
    print("RENDER_RTSP_TRIAL_START",flush=True)
    auth=AuthData.load(payload)
    profile=SimpleNamespace(require_auth=lambda:auth)
    with RtspSession(profile,did=did,region="sg",timeout=5) as s:
        api=CloudApi(s)
        devices,dids=candidate_inventory(api)
        device=devices.get(did,{})
        if did not in dids or device.get("model")!=TARGET_MODEL or device.get("name")!=TARGET_NAME:
            raise FrameDecodeError("RTSP_TARGET_NOT_VERIFIED")
        if device.get("online") is not True:raise FrameDecodeError("RTSP_TARGET_OFFLINE")
        s.pinned=True
        try:
            rtsp=api.call_action(did,8,1,[2])
            host,url=bound_secure_link(rtsp,did)
            result=decode_verified(host,url)
        finally:
            stopped=False
            if s.started:
                try:
                    close=api.call_action(did,8,2,[])
                    stopped=(isinstance(close,dict) and type(close.get("code")) is int and close["code"]==0
                        and str(close.get("did",did))==did and close.get("siid",8)==8
                        and close.get("aiid",2)==2 and close.get("out",[])==[])
                except Exception:pass
                print("RENDER_RTSP_STOP "+("CONFIRMED" if stopped else "UNCONFIRMED"),flush=True)
                if not stopped:raise FrameDecodeError("RTSP_STOP_UNCONFIRMED") from None
        print("RENDER_RTSP_FRAME_DECODED bytes="+str(result["jpeg_bytes"]),flush=True)
        return result
