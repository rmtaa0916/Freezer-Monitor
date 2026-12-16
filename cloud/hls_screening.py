"""F41-F43: bounded, balanced HLS screening on existing admitted captures.
No camera start/stop, scheduler, credentials or persistent session ownership here.
"""
import os,random,time,threading
from collections import namedtuple
from hls_provisioning_contract import GUARD_SECONDS
from live_frame_check import FrameDecodeError,trusted_hls

Arm=namedtuple("Arm","name profile budget offsets client")
ARMS=(
 Arm("PY8",2,8,(0,1.5,4.5),"python"),
 Arm("DELAY12",2,12,(3,6,10),"python"),
 Arm("PY20",2,20,(0,2,5,9,14,18),"python"),
 Arm("HTTPX20",2,20,(0,2,5,9,14,18),"httpx"),
 Arm("REVALIDATE20",2,20,(0,2,5,9,14,18),"revalidate"),
 Arm("PROFILE1_20",1,20,(0,2,5,9,14,18),"python"),
)
SLOT_SECONDS=300
SLOTS=60
_lock=threading.Lock()
_seen=set()

def assigned_arm(start,now):
    if type(start) is not int or type(now) not in (int,float) or now<start:
        return None
    slot=int((now-start)//SLOT_SECONDS)
    if not 0<=slot<SLOTS:return None
    block,index=divmod(slot,len(ARMS))
    arms=list(ARMS)
    random.Random(start+block).shuffle(arms)
    return slot,arms[index]

def claim(config=None,now=None):
    config=os.environ if config is None else config
    if config.get("FREEZER_HLS_SCREEN_ENABLED")!="1":return None
    try:start=int(config.get("FREEZER_HLS_SCREEN_START_EPOCH",""))
    except (ValueError,TypeError):return None
    if start<=0:return None
    trial=assigned_arm(start,time.time() if now is None else now)
    if trial is None:return None
    slot,arm=trial
    with _lock:
        key=(start,slot)
        if key in _seen:return None
        if len(_seen)>=120:return None
        _seen.add(key)
    return slot,arm

def httpx_playlist(url,*,monotonic,timeout,revalidate=False):
    import httpx
    from hls_transport_diagnostic import MAX_PLAYLIST_BYTES,PLAYLIST_TAG
    url=trusted_hls({"code":0,"out":[url]})
    headers={"Accept":"application/vnd.apple.mpegurl, application/x-mpegURL, */*",
             "Accept-Encoding":"identity",
             "User-Agent":"Coldwatch-HLS-Transport-Diagnostic/1"}
    if revalidate:
        headers.update({"Cache-Control":"no-cache","Pragma":"no-cache"})
    result={"https_status":None,"playlist_valid":False,"https_error":None}
    started=monotonic()
    try:
        with httpx.Client(verify=True,follow_redirects=False,trust_env=False,
                          timeout=max(.1,timeout)) as client:
            with client.stream("GET",url,headers=headers) as r:
                result["https_status"]=r.status_code
                if r.status_code==200:
                    body=bytearray()
                    for chunk in r.iter_raw():
                        if monotonic()-started>=timeout:
                            result["https_error"]="TIMEOUT";break
                        body.extend(chunk)
                        if len(body)>MAX_PLAYLIST_BYTES:break
                    result["playlist_valid"]=(result["https_error"] is None
                        and len(body)<=MAX_PLAYLIST_BYTES and body.startswith(b"#EXTM3U")
                        and PLAYLIST_TAG.search(body) is not None)
    except httpx.TimeoutException:result["https_error"]="TIMEOUT"
    except httpx.TransportError:result["https_error"]="NETWORK_ERROR"
    except Exception:result["https_error"]="HTTP_PROTOCOL_ERROR"
    return result

def observe(url,arm,provisioning,*,python_get,clock,pause,report,httpx_get=None):
    """Probe only the original provider URL; never expose it. Admission budget
    is not a hard total runtime; underlying network/decoder deadlines remain."""
    from hls_transport_diagnostic import integrated_playlist_failure,playlist_retryable
    if arm not in ARMS:raise ValueError("SCREEN_ARM_INVALID")
    state=provisioning.get("expiration_state")
    ttl=provisioning.get("expiration_remaining_s")
    if not (state=="UNVERIFIED" or state=="READY" and type(ttl) is int
            and ttl>arm.budget+30+GUARD_SECONDS):
        raise FrameDecodeError("STREAM_PROBE_FAILED")
    started=clock()
    last="UPSTREAM_TIMEOUT"
    report["http_positive"]=False
    for i,offset in enumerate(arm.offsets,1):
        delay=max(0,offset-(clock()-started))
        if clock()-started+delay>=arm.budget:break
        if delay:pause(delay)
        remaining=arm.budget-(clock()-started)
        if remaining<.2:break
        if arm.client=="python":
            r=python_get(url,monotonic=clock,timeout=min(2.,remaining))
        else:
            getter=httpx_playlist if httpx_get is None else httpx_get
            r=getter(url,monotonic=clock,timeout=min(2.,remaining),revalidate=arm.client=="revalidate")
        code=r.get("https_status")
        error=r.get("https_error")
        valid=r.get("playlist_valid") is True and error is None
        elapsed=round((clock()-started)*1000)
        report["probes"]=i
        report["last_http"]=code if type(code) is int and 100<=code<=599 else None
        print("F41_HTTP arm="+arm.name+" probe="+str(i)+" code="+str(report["last_http"])
              +" valid="+str(int(valid))+" elapsed_ms="+str(elapsed),flush=True)
        if code in (401,403,429):
            raise FrameDecodeError("UPSTREAM_RATE_LIMIT" if code==429 else "UPSTREAM_ACCESS_REJECTED")
        if error in ("TLS_ERROR","HTTP_PROTOCOL_ERROR") or code==200 and not valid:
            raise FrameDecodeError("STREAM_PROBE_FAILED")
        # HTTPX TransportError may include TLS failures; do not retry ambiguous
        # errors on that path or reprovision based on them.
        if arm.client!="python" and error is not None:
            raise FrameDecodeError("STREAM_PROBE_FAILED")
        if code==200 and valid:
            report["http_positive"]=True
            report["ready_ms"]=elapsed
            if clock()-started>=arm.budget:raise FrameDecodeError("UPSTREAM_TIMEOUT")
            return
        if not playlist_retryable(r,True):raise FrameDecodeError("STREAM_PROBE_FAILED")
        last=integrated_playlist_failure(r,True)
    raise FrameDecodeError(last)
