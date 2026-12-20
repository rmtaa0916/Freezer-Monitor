"""Opt-in, one-stream HLS transport comparison. Signed URLs never leave memory."""
import base64
import hashlib
import http.client
import os
import json
import re
import socket
import ssl
import time
from types import SimpleNamespace
from urllib.parse import urlsplit

from live_frame_check import (
    ACTION, AuthData, CaptureSession, CloudApi, FrameDecodeError, Session,
    TARGET_MODEL, TARGET_NAME, candidate_inventory, check_frame, extract_jpeg,
    trusted_hls,
)

from hls_provisioning_contract import inspect_provisioning, classify_transport, GUARD_SECONDS
from capture_metadata import jpeg_metadata

STREAM_STATUS_PATH = "/app/v2/miotspec/prop/get"
MAX_PLAYLIST_BYTES = 256 * 1024
# F08: retry only readiness of the exact same signed playlist, never stream start.
PLAYLIST_READY_DELAYS = (1.5, 3.0)
# F14: one late readiness GET, within the existing 12-second total budget.
PLAYLIST_LATE_DELAYS = (1.5, 3.0, 3.0)
PLAYLIST_READY_BUDGET = 12.0
PLAYLIST_TAG = re.compile(rb"(?m)^#(?:EXTINF:|EXT-X-STREAM-INF:)")
CONTENT_TYPES = {
    "application/vnd.apple.mpegurl", "application/x-mpegurl",
    "audio/mpegurl", "audio/x-mpegurl",
}
FFMPEG_FAILURES = {
    "UPSTREAM_RATE_LIMIT", "UPSTREAM_ACCESS_REJECTED", "UPSTREAM_NOT_FOUND",
    "UPSTREAM_UNAVAILABLE", "UPSTREAM_TIMEOUT", "UPSTREAM_CONNECTION_FAILED",
    "PROTOCOL_BLOCKED", "STREAM_FORMAT_INVALID", "STREAM_PROBE_FAILED",
    "FFMPEG_NONZERO_EXIT", "DECODER_TIMEOUT", "DECODER_START_FAILED",
    "EMPTY_FRAME", "JPEG_INVALID",
}
class TransportSession(CaptureSession):
    """Allow one identity-pinned stream start and one best-effort stop."""
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.identity_pinned = False
        self.stop_attempted = False
        self.pre_reset_enabled = False
        self.pre_reset_sent = False
        self.pre_reset_confirmed = False
        self.status_read_attempted = False
        self.prestart_status_read_enabled = False
        self.prestart_status_read_attempted = False
        self.active_status_read_enabled = False
        self.active_status_read_attempted = False
        self.paired_followup_enabled = False
        self.paired_followup_attempted = False

    def _request(self, method, path, **kwargs):
        if path == STREAM_STATUS_PATH:
            expected = {"datasource": 1, "params": [{"did": self.did, "siid": 7, "piid": 9}]}
            if (not self.identity_pinned or method != "POST"
                    or kwargs.get("json_body") != expected):
                raise ValueError("STREAM_STATUS_READ_NOT_ALLOWED")
            if self.stop_attempted:
                if self.status_read_attempted:
                    raise ValueError("STREAM_STATUS_READ_NOT_ALLOWED")
                self.status_read_attempted = True
            elif (not self.started and getattr(self,"prestart_status_read_enabled",False)
                    and not getattr(self,"prestart_status_read_attempted",False)):
                self.prestart_status_read_attempted = True
            elif (self.started and self.active_status_read_enabled
                    and not self.active_status_read_attempted):
                self.active_status_read_attempted = True
            elif (self.started and self.active_status_read_attempted and
                  getattr(self,"paired_followup_enabled",False) and not getattr(self,"paired_followup_attempted",False)):
                self.paired_followup_attempted = True
            else:
                raise ValueError("STREAM_STATUS_READ_NOT_ALLOWED")
            kwargs["retry_on_401"] = False
            return Session._request(self, method, path, **kwargs)
        if path == ACTION:
            body = kwargs.get("json_body")
            params = body.get("params") if isinstance(body, dict) else None
            if (self.identity_pinned and not self.started and method=="POST" and
                    getattr(self,"pre_reset_enabled",False) and not getattr(self,"pre_reset_sent",False)
                    and body=={"params":{"did":self.did,"siid":7,"aiid":2,"in":[]}}):
                self.pre_reset_sent=True
                kwargs["retry_on_401"]=False
                return Session._request(self,method,path,**kwargs)
            if (getattr(self,"pre_reset_enabled",False) and not self.started and
                    body=={"params":{"did":self.did,"siid":7,"aiid":1,"in":[self.video_attribute]}}
                    and not getattr(self,"pre_reset_confirmed",False)):
                raise ValueError("PRE_RESET_NOT_CONFIRMED")
            if (self.identity_pinned and self.started and not self.stop_attempted
                    and method == "POST" and isinstance(params, dict)
                    and body == {"params": {"did": self.did, "siid": 7, "aiid": 2, "in": []}}):
                self.stop_attempted = True
                kwargs["retry_on_401"] = False
                return Session._request(self, method, path, **kwargs)
        return super()._request(method, path, **kwargs)


def _stream_status_value(response, did):
    """Accept only the requested property; never expose raw provider values."""
    if isinstance(response, dict):
        if type(response.get("code")) is not int or response["code"] != 0:
            return "REJECTED"
        response = response.get("result")
    if not isinstance(response, list) or len(response) != 1:
        return "INVALID"
    item = response[0]
    if (not isinstance(item, dict) or str(item.get("did")) != did or
            type(item.get("siid")) is not int or item["siid"] != 7 or
            type(item.get("piid")) is not int or item["piid"] != 9 or
            type(item.get("code")) is not int):
        return "INVALID"
    if item["code"] != 0:
        return "REJECTED"
    value = item.get("value")
    return {1: "AVAILABLE", 2: "IN_USE", 3: "UNAVAILABLE"}.get(value, "INVALID") if type(value) is int else "INVALID"


def _read_stream_status(session, did):
    try:
        response = session._request(
            "POST", STREAM_STATUS_PATH,
            json_body={"datasource": 1, "params": [{"did": did, "siid": 7, "piid": 9}]})
        return _stream_status_value(response, did)
    except Exception:
        return "READ_FAILED"


def _stop_valid(result, did):
    return (isinstance(result, dict) and type(result.get("code")) is int and
            result["code"] == 0 and result.get("out", []) == [] and
            str(result.get("did", did)) == did and
            ("siid" not in result or (type(result["siid"]) is int and result["siid"] == 7)) and
            ("aiid" not in result or (type(result["aiid"]) is int and result["aiid"] == 2)))


def provider_wait_trial_arm(now):
    # One bounded staging experiment, Dec 19, 12:00–13:00 UTC. Inactive otherwise.
    start = 1797681600
    slot = int((now - start) // 300)
    if not 0 <= slot < 12:
        return None
    # Each consecutive pair includes one of each arm, with order flipped each pair.
    return "WAIT15" if slot % 4 in (1, 2) else "CONTROL"


def provider_playlist_recovery(url, *, status_reader, direct_get, clock, pause, started,
                               trial_arm=None):
    """After a rapid decoder 404, observe the active stream and check the
    original HTTPS playlist at most twice before admitting another decode.
    No signed URLs, response bodies or credentials are logged.
    """
    state=status_reader()
    if state not in ("AVAILABLE","IN_USE","UNAVAILABLE","REJECTED","INVALID","READ_FAILED"):
        state="UNKNOWN"
    print("F40_ACTIVE_STREAM_STATE status="+state,flush=True)
    # Bound the time for admitting the next decode, not its own timeout.
    last_reason="UPSTREAM_NOT_FOUND"
    extended = trial_arm == "WAIT15"
    budget = 15.0 if extended else 8.0
    steps = (2., 5., 10., 14.) if extended else (1.5, 3.0)
    for index,step in enumerate(steps,1):
        delay = max(0., step-(clock()-started)) if extended else step
        remaining=budget-(clock()-started)
        if remaining<=delay+.5:
            break
        if delay:
            pause(delay)
        remaining=budget-(clock()-started)
        if remaining<=.5:
            break
        direct=direct_get(url,monotonic=clock,timeout=min(2.,remaining))
        code=direct.get("https_status")
        error=direct.get("https_error")
        valid=direct.get("playlist_valid") is True
        label=str(code) if type(code) is int and 100<=code<=599 else "UNKNOWN"
        kind=error if error in ("TLS_ERROR","TIMEOUT","HTTP_PROTOCOL_ERROR","NETWORK_ERROR") else "NONE" if error is None else "UNKNOWN"
        if trial_arm is not None:
            print("WAIT15_PROBE arm="+trial_arm+" elapsed_ms="+
                  str(round((clock()-started)*1000))+" http="+label+
                  " valid="+str(int(valid)),flush=True)
        print("F40_PLAYLIST_READINESS probe="+str(index)+" http="+label+
              " valid="+str(int(valid))+" error="+kind,flush=True)
        if code in (401,403):
            raise FrameDecodeError("UPSTREAM_ACCESS_REJECTED")
        if code==429:
            raise FrameDecodeError("UPSTREAM_RATE_LIMIT")
        if error=="TLS_ERROR":
            raise FrameDecodeError("STREAM_PROBE_FAILED")
        if code==200 and valid and error is None:
            if clock()-started<budget:
                print("F40_PROVIDER_READY",flush=True)
                return
            last_reason="UPSTREAM_TIMEOUT"
            break
        if code==200:
            raise FrameDecodeError("STREAM_FORMAT_INVALID")
        if not playlist_retryable(direct,True):
            raise FrameDecodeError("STREAM_PROBE_FAILED")
        last_reason=integrated_playlist_failure(direct,True)
        if clock()-started>=budget:
            break
    print("F40_PROVIDER_NOT_READY reason="+last_reason,flush=True)
    raise FrameDecodeError(last_reason)


def manifest_order_trial_arm(now):
    # 22:00–23:00 Manila, Dec 19. Inactive outside this window.
    start=1797688800
    slot=int((now-start)//300)
    if not 0<=slot<12:
        return None
    return "MANIFEST_FIRST" if slot%4 in (1,2) else "DECODER_FIRST"


def observe_initial_manifest(url, *, direct_get, clock):
    """One bounded check on an already admitted provider URL; never log it."""
    t0=clock()
    r=direct_get(url,monotonic=clock,timeout=2.)
    status=r.get("https_status")
    err=r.get("https_error")
    valid=r.get("playlist_valid") is True and err is None
    label=str(status) if type(status) is int and 100<=status<=599 else "UNKNOWN"
    kind=err if err in ("TLS_ERROR","TIMEOUT","HTTP_PROTOCOL_ERROR","NETWORK_ERROR") else "NONE" if err is None else "UNKNOWN"
    print("MANIFEST_AB_PROBE http="+label+" valid="+str(int(valid))+
          " error="+kind+" elapsed_ms="+str(round((clock()-t0)*1000)),flush=True)
    if status in (401,403,429):
        raise FrameDecodeError("UPSTREAM_RATE_LIMIT" if status==429 else "UPSTREAM_ACCESS_REJECTED")
    if err in ("TLS_ERROR","HTTP_PROTOCOL_ERROR"):
        raise FrameDecodeError("STREAM_PROBE_FAILED")
    if status==200 and not valid:
        raise FrameDecodeError("STREAM_FORMAT_INVALID")
    if type(status) is int and 300<=status<400:
        raise FrameDecodeError("STREAM_PROBE_FAILED")


def decode_with_readiness(url, *, calibration, decoder, provisioning,
                          monotonic=None, sleeper=None, provider_recovery=None):
    """One bounded same-address decode retry after a rapid, definitive 404.
    No URL modification, new stream, independent GET or authentication retry.
    """
    clock = time.monotonic if monotonic is None else monotonic
    pause = time.sleep if sleeper is None else sleeper
    started = clock()
    try:
        return decoder(url, calibration=calibration)
    except FrameDecodeError as error:
        if (error.reason != "UPSTREAM_NOT_FOUND" or clock()-started > 2
                or not readiness_allowed(provisioning, True)):
            raise
        if provider_recovery is not None:
            provider_recovery(url,clock=clock,pause=pause,started=started)
        else:
            pause(1.5)
            if clock()-started > 4:
                raise
        print("F36_SAME_STREAM_RETRY reason=EARLY_404", flush=True)
        return decoder(url, calibration=calibration)


def _capture_and_compare(payload, did, profile, result, *, monotonic=None,
                         direct_get=None, decoder=None, snapshot_sink=None,
                         readiness_retry=False, sleeper=None, allow_ready_expiry_retry=False,
                         transient_retry=False, late_readiness=False,
                         decoder_first=False, provisioning_observer=None,
                         post_failure_status=False, same_stream_retry=False,
                         provider_readiness=False, screening=None):
    """Pin identity, start once, compare both readers, then stop once if started."""
    auth = AuthData.load(payload)
    auth_profile = SimpleNamespace(require_auth=lambda: auth)
    cleanup = "NOT_NEEDED"
    with TransportSession(auth_profile, did, video_attribute=profile,
                          region="sg", timeout=12) as session:
        api = CloudApi(session)
        if provider_readiness:
            session.active_status_read_enabled=True
        try:
            devices, dids = candidate_inventory(api)
            device = devices.get(did, {})
            if (did not in dids or device.get("model") != TARGET_MODEL or
                    device.get("name") != TARGET_NAME):
                raise ValueError("TARGET_IDENTITY_MISMATCH")
            if device.get("online") is not True:
                raise ValueError("TARGET_OFFLINE")
            session.identity_pinned = True
            stream = api.call_action(did, 7, 1, [profile])
            if not isinstance(stream, dict) or str(stream.get("did", did)) != did:
                raise ValueError("TARGET_IDENTITY_MISMATCH")
            received_at = time.time()
            url, provisioning = inspect_provisioning(
                stream, did, received_at=received_at, now=time.time())
            result["provisioning"] = provisioning
            if url is None:
                result["transport_classification"] = "PROVISIONING_REJECTED"
                raise ValueError("STREAM_ACTION_REJECTED")
            if provisioning_observer is not None:
                provisioning_observer(hashlib.sha256(url.encode("utf-8")).digest())
            if screening is not None:
                from hls_screening import observe
                arm, trial = screening
                original_decoder = extract_jpeg if decoder is None else decoder
                def decoder(address, *, calibration):
                    observe(address,arm,provisioning,
                        python_get=direct_playlist_get if direct_get is None else direct_get,
                        clock=time.monotonic if monotonic is None else monotonic,
                        pause=time.sleep if sleeper is None else sleeper,report=trial)
                    return original_decoder(address,calibration=calibration)
            elif same_stream_retry:
                original_decoder = extract_jpeg if decoder is None else decoder
                trial_arm = provider_wait_trial_arm(time.time()) if provider_readiness else None
                if trial_arm == "WAIT15" and provisioning.get("expiration_state") != "UNVERIFIED":
                    ttl = provisioning.get("expiration_remaining_s")
                    if not (provisioning.get("expiration_state") == "READY"
                            and type(ttl) is int and ttl > 15 + GUARD_SECONDS):
                        trial_arm = None
                if trial_arm is not None:
                    print("WAIT15_ARM "+trial_arm,flush=True)
                def recovery(address, **kwargs):
                    return provider_playlist_recovery(
                        address,status_reader=lambda:_read_stream_status(session,did),
                        direct_get=direct_playlist_get if direct_get is None else direct_get,
                        trial_arm=trial_arm, **kwargs)
                def decoder(address, *, calibration):
                    arm=manifest_order_trial_arm(time.time()) if provider_readiness else None
                    if arm is not None:
                        print("MANIFEST_AB_ARM "+arm,flush=True)
                    if arm=="MANIFEST_FIRST":
                        ttl=provisioning.get("expiration_remaining_s")
                        state=provisioning.get("expiration_state")
                        if state=="UNVERIFIED" or (state=="READY" and type(ttl) is int and ttl>15+GUARD_SECONDS):
                            observe_initial_manifest(address,
                                direct_get=direct_playlist_get if direct_get is None else direct_get,
                                clock=time.monotonic if monotonic is None else monotonic)
                        else:
                            print("MANIFEST_AB_PROBE_SKIPPED_EXPIRY",flush=True)
                    return decode_with_readiness(
                        address, calibration=calibration, decoder=original_decoder,
                        provisioning=provisioning, monotonic=monotonic, sleeper=sleeper,
                        provider_recovery=recovery if provider_readiness else None)
            _compare_same_url(url, profile, result, monotonic=monotonic,
                              direct_get=direct_get, decoder=decoder, snapshot_sink=snapshot_sink,
                              readiness_retry=(readiness_retry and readiness_allowed(provisioning, allow_ready_expiry_retry)),
                              sleeper=sleeper, transient_retry=transient_retry,
                              late_readiness=late_readiness, decoder_first=decoder_first)
            if decoder_first:
                result["transport_classification"] = (
                    "DIRECT_DECODER_JPEG_UNVERIFIED"
                    if result["ffmpeg_status"] == "JPEG_DECODED"
                    else "DIRECT_DECODER_FAILED")
            else:
                result["transport_classification"] = classify_transport(
                    provisioning, result["https_status"], result["playlist_valid"],
                    result["ffmpeg_status"])
            return {"jpeg_bytes": result["jpeg_bytes"], "fingerprint": "0" * 16}
        finally:
            if session.started and session.identity_pinned:
                try:
                    stopped = api.call_action(did, 7, 2, [])
                    cleanup = "STOP_CONFIRMED" if _stop_valid(stopped, did) else "STOP_REJECTED"
                except Exception:
                    cleanup = "STOP_FAILED"
            result["stream_cleanup_status"] = cleanup
            # F20: one read-only observation after the final confirmed 404 and stop.
            # Do not delay cleanup, start a stream, refresh auth or affect acceptance.
            if (post_failure_status and cleanup == "STOP_CONFIRMED" and
                    (result.get("https_status") == 404 or
                     (result.get("transport_mode") == "DIRECT_DECODER" and
                      result.get("https_status") is None)) and
                    result.get("https_error") is None and
                    result.get("ffmpeg_status") == "UPSTREAM_NOT_FOUND" and
                    result.get("jpeg_bytes") == 0 and
                    result.get("jpeg_valid") is False):
                state = _read_stream_status(session, did)
                print("F20_POST_STOP_STREAM_STATUS status="+state, flush=True)


def _content_type_bucket(value):
    value = (value or "").split(";", 1)[0].strip().lower()
    if not value:
        return "MISSING"
    if value in CONTENT_TYPES:
        return "MPEGURL"
    if value.startswith("text/"):
        return "TEXT"
    return "OTHER"


def direct_playlist_get(url, *, monotonic=None, timeout=8):
    """GET one trusted provider URL without following redirects or returning body."""
    monotonic = time.monotonic if monotonic is None else monotonic
    url = trusted_hls({"code": 0, "out": [url]})
    parts = urlsplit(url)
    host = (parts.hostname or "").lower()
    target = parts.path or "/"
    if parts.query:
        target += "?" + parts.query
    status = None
    content_type = "MISSING"
    playlist_valid = False
    body_size = 0
    error = None
    connection = None
    started = monotonic()
    try:
        connection = http.client.HTTPSConnection(
            host, parts.port or 443, timeout=min(8, max(0.1, timeout)), context=ssl.create_default_context()
        )
        connection.request("GET", target, headers={
            "Accept": "application/vnd.apple.mpegurl, application/x-mpegURL, */*",
            "Accept-Encoding": "identity",
            "User-Agent": "Coldwatch-HLS-Transport-Diagnostic/1",
        })
        response = connection.getresponse()
        status = int(response.status)
        content_type = _content_type_bucket(response.getheader("Content-Type"))
        body = response.read(MAX_PLAYLIST_BYTES + 1)
        body_size = len(body)
        playlist_valid = (
            status == 200 and body_size <= MAX_PLAYLIST_BYTES
            and body.startswith(b"#EXTM3U") and PLAYLIST_TAG.search(body) is not None
        )
        response.close()
    except ssl.SSLError:
        error = "TLS_ERROR"
    except (socket.timeout, TimeoutError):
        error = "TIMEOUT"
    except http.client.HTTPException:
        error = "HTTP_PROTOCOL_ERROR"
    except OSError:
        error = "NETWORK_ERROR"
    except Exception:
        error = "NETWORK_ERROR"
    finally:
        if connection is not None:
            try:
                connection.close()
            except Exception:
                pass
    elapsed = max(0, round((monotonic() - started) * 1000))
    return {
        "host": host,
        "https_status": status,
        "https_content_type": content_type,
        "https_elapsed_ms": elapsed,
        "playlist_valid": bool(playlist_valid),
        "playlist_bytes_read": min(body_size, MAX_PLAYLIST_BYTES + 1),
        "https_error": error,
    }


def playlist_retryable(direct, transient_retry=False):
    """Retry the identical provider URL only; never bypass security failures."""
    status, error = direct.get("https_status"), direct.get("https_error")
    if status == 404 and error is None:
        return True
    if not transient_retry:
        return False
    return ((status is None and error in ("TIMEOUT", "NETWORK_ERROR"))
            or (status in (502, 503, 504) and error is None))


def integrated_playlist_failure(result, transient_retry=False):
    status = result.get("https_status")
    if status == 404:
        return "UPSTREAM_NOT_FOUND"
    if transient_retry:
        if status in (401, 403):
            return "UPSTREAM_ACCESS_REJECTED"
        if status == 429:
            return "UPSTREAM_RATE_LIMIT"
        if status in (502, 503, 504):
            return "UPSTREAM_UNAVAILABLE"
        if status is None and result.get("https_error") == "TIMEOUT":
            return "UPSTREAM_TIMEOUT"
        if status is None and result.get("https_error") == "NETWORK_ERROR":
            return "UPSTREAM_CONNECTION_FAILED"
    return "STREAM_FORMAT_INVALID"


def _compare_same_url(url, profile, result, *, monotonic=None, direct_get=None, decoder=None,
                      snapshot_sink=None, readiness_retry=False, sleeper=None,
                      transient_retry=False, late_readiness=False, decoder_first=False):
    monotonic = time.monotonic if monotonic is None else monotonic
    sleeper = time.sleep if sleeper is None else sleeper
    direct_get = direct_playlist_get if direct_get is None else direct_get
    decoder = extract_jpeg if decoder is None else decoder
    # Keep the exact provider address; no redirect, new stream, token rewrite or profile switch.
    ready_started = monotonic()
    # F15: explicitly selected direct decoder route. No independent playlist
    # probe, extra stream action, URL rewrite, or fabricated HTTP success.
    # The same provider URL has already passed identity and provisioning checks.
    if decoder_first:
        direct = {"https_status": None, "playlist_valid": False,
                  "https_error": None, "transport_mode": "DIRECT_DECODER"}
        attempts = 0
    else:
        direct = direct_get(url, monotonic=monotonic)
        attempts = 1
        direct["transport_mode"] = "PLAYLIST_PROBE"
    first_status = direct.get("https_status")
    if readiness_retry and not decoder_first:
        delays = PLAYLIST_LATE_DELAYS if late_readiness else PLAYLIST_READY_DELAYS
        for index, delay in enumerate(delays):
            # The additional probe is for a persistent clean 404 only, not repeated network errors.
            if index>=len(PLAYLIST_READY_DELAYS) and not (direct.get('https_status')==404 and direct.get('https_error') is None):
                break
            # Optional F13: bounded transient GET retries, never TLS/auth/rate-limit errors.
            if not playlist_retryable(direct, transient_retry):
                break
            remaining = PLAYLIST_READY_BUDGET - (monotonic() - ready_started)
            if remaining <= delay + 0.5:
                break
            sleeper(delay)
            remaining = PLAYLIST_READY_BUDGET - (monotonic() - ready_started)
            if remaining <= 0.5:
                break
            direct = direct_get(url, monotonic=monotonic, timeout=min(8, remaining))
            attempts += 1
        result.update(playlist_readiness_attempts=attempts, playlist_first_https_status=first_status,
                      playlist_readiness_elapsed_ms=max(0, round((monotonic()-ready_started)*1000)))
    started = monotonic()
    try:
        jpeg = decoder(url, calibration=True)
    except FrameDecodeError as error:
        ffmpeg_status = error.reason if error.reason in FFMPEG_FAILURES else "FFMPEG_FAILED"
        jpeg_valid = False
        jpeg_bytes = 0
    except Exception:
        ffmpeg_status = "FFMPEG_FAILED"
        jpeg_valid = False
        jpeg_bytes = 0
    else:
        ffmpeg_status = "JPEG_DECODED"
        jpeg_valid = bool(jpeg.startswith(b"\xff\xd8") and jpeg.endswith(b"\xff\xd9"))
        jpeg_bytes = len(jpeg) if jpeg_valid else 0
        if jpeg_valid and snapshot_sink is not None and len(jpeg) <= 262144:
            snapshot_sink(jpeg)
        del jpeg
    result.update(direct)
    result.update({
        "profile": profile,
        "ffmpeg_status": ffmpeg_status,
        "ffmpeg_elapsed_ms": max(0, round((monotonic() - started) * 1000)),
        "jpeg_valid": bool(jpeg_valid),
        "jpeg_bytes": jpeg_bytes,
        "monitoring_enabled": False,
        "fresh_frame_verified": False,
        "reading": None,
        "validated": False,
    })
    # The caller receives only a marker through check_frame; optional image stays in private memory.
    return {"jpeg_bytes": jpeg_bytes, "fingerprint": "0" * 16}


def private_snapshot_enabled(config=None, now=None):
    """A separate, default-off, bounded admission window for private evidence."""
    config = os.environ if config is None else config
    now = time.time() if now is None else now
    start, end = (config.get("FREEZER_HLS_PRIVATE_SNAPSHOT_"+k+"_UTC","") for k in ("START","END"))
    if (config.get("FREEZER_HLS_PRIVATE_SNAPSHOT_ENABLED") != "1"
            or not all(isinstance(v,str) and re.fullmatch(r"[0-9]{10}",v) for v in (start,end))):
        return False
    start,end=int(start),int(end)
    return 0 < end-start <= 120 and start <= now < end


def diagnose_hls_transport(data, key, *, now=None, monotonic=None, direct_get=None, decoder=None, config=None):
    """Start one HLS stream, then compare direct HTTPS and FFmpeg on its URL."""
    required = {"revision", "envelope", "expected_device_id", "video_attribute", "intent"}
    if (not isinstance(data, dict) or set(data) not in (required, required | {"include_snapshot"})
            or type(data.get("video_attribute")) is not int
            or data["video_attribute"] not in (1, 2)
            or data.get("intent") != "compare-hls-transport"):
        raise ValueError("HLS_TRANSPORT_REQUEST_INVALID")

    include_snapshot = data.get("include_snapshot", False)
    if type(include_snapshot) is not bool or (include_snapshot and
            (data["video_attribute"] != 2 or not private_snapshot_enabled(config, now))):
        raise ValueError("HLS_PRIVATE_SNAPSHOT_REJECTED")
    private_sample = []
    started_ms = round(time.time()*1000)
    def retain(jpeg):
        # Retain one exact decoded frame only, never a new request.
        if not private_sample:
            private_sample.append((jpeg, round(time.time()*1000)))

    profile = data["video_attribute"]
    checked_request = {key_name: data[key_name] for key_name in ("revision", "envelope", "expected_device_id")}
    result = {
        "status": "HLS_TRANSPORT_NOT_RUN",
        "provisioning": None,
        "transport_classification": "NOT_RUN",
        "profile": profile,
        "host": None,
        "https_status": None,
        "https_content_type": "MISSING",
        "https_elapsed_ms": None,
        "playlist_valid": False,
        "playlist_bytes_read": 0,
        "https_error": None,
        "ffmpeg_status": "NOT_RUN",
        "ffmpeg_elapsed_ms": None,
        "jpeg_valid": False,
        "jpeg_bytes": 0,
        "stream_cleanup_status": "NOT_NEEDED",
        "monitoring_enabled": False,
        "fresh_frame_verified": False,
        "reading": None,
        "validated": False,
    }

    def probe(payload, device_id):
        return _capture_and_compare(payload, device_id, profile, result,
                                    monotonic=monotonic, direct_get=direct_get,
                                    decoder=decoder, snapshot_sink=retain if include_snapshot else None,
                                    readiness_retry=(include_snapshot and (os.environ if config is None else config).get("FREEZER_HLS_PLAYLIST_READINESS_ENABLED") == "1"))

    checked = check_frame(checked_request, key, probe=probe, now=now)
    if result["ffmpeg_status"] != "NOT_RUN":
        result["status"] = "HLS_TRANSPORT_DIAGNOSTIC_COMPLETE"
        result["revision"] = checked.get("revision")
    else:
        result["status"] = checked.get("status", "HLS_TRANSPORT_DIAGNOSTIC_FAILED")
        result["failure_reason"] = checked.get("decoder_reason")
        result["revision"] = checked.get("revision")
    image = None
    if include_snapshot:
        result["snapshot_status"] = "SNAPSHOT_UNAVAILABLE"
        if (private_sample and result["status"] == "HLS_TRANSPORT_DIAGNOSTIC_COMPLETE"
                and result["stream_cleanup_status"] == "STOP_CONFIRMED"
                and result["https_status"] == 200 and result["playlist_valid"] is True
                and result["ffmpeg_status"] == "JPEG_DECODED" and result["jpeg_valid"] is True):
            raw, decoded_ms = private_sample[0]
            meta = jpeg_metadata(raw)
            if (meta.get("calibrated_dimensions") is True
                    and len(raw) == result["jpeg_bytes"]
                    and 0 <= decoded_ms-started_ms <= 120000):
                digest = hashlib.sha256(raw).hexdigest()
                result.update(snapshot_status="PRIVATE_SNAPSHOT_READY", image_sha256=digest,
                              fingerprint=digest[:16], observed_dimensions={"width":meta["width"],"height":meta["height"]},
                              request_started_ms=started_ms, frame_decoded_ms=decoded_ms)
                image = base64.b64encode(raw).decode("ascii")
    # Image data is attached only AFTER the sanitized metadata log.
    print("HLS_TRANSPORT_DIAGNOSTIC " + json.dumps(result, separators=(",", ":")), flush=True)
    if image is not None:
        result["image_b64"] = image
    return result



def readiness_allowed(provisioning, allow_ready_expiry_retry=False):
    """F11: only admit known-fresh retries when the existing TTL covers the
    entire readiness budget plus the original expiration guard. No URL changes."""
    state = provisioning.get("expiration_state")
    ttl = provisioning.get("expiration_remaining_s")
    return state == "UNVERIFIED" or (
        allow_ready_expiry_retry and state == "READY" and type(ttl) is int
        and ttl > PLAYLIST_READY_BUDGET + GUARD_SECONDS
    )


def integrated_transport_evidence(result):
    """Strictly allowlisted diagnostic metadata, never addresses or credentials."""
    p = result.get("provisioning") or {}
    e = {}
    choices = {
        "response_shape": (p, {"LEGACY_URL_ONLY","POSITIONAL","TAGGED"}),
        "expiration_kind": (p, {"MISSING","INVALID","DURATION_SECONDS","UNIX_SECONDS","UNIX_MILLISECONDS"}),
        "expiration_state": (p, {"UNVERIFIED","READY","EXPIRED","NEAR_EXPIRY","OUT_OF_RANGE"}),
        "provisioning_status": (p, {"READY","EXPIRATION_UNVERIFIED","STREAM_EXPIRATION_GUARD","EXPIRATION_INVALID","ACTION_REJECTED"}),
        "ffmpeg_status": (result, FFMPEG_FAILURES | {"JPEG_DECODED","FFMPEG_FAILED"}),
        "stream_cleanup_status": (result, {"STOP_CONFIRMED","STOP_REJECTED","STOP_FAILED","NOT_NEEDED"}),
        "transport_classification": (result, {"UPSTREAM_PLAYLIST_404_FRESH_PROVISIONING","UPSTREAM_PLAYLIST_404_EXPIRATION_UNVERIFIED","PLAYLIST_AND_DECODER_OK_FRESHNESS_UNVERIFIED","PLAYLIST_OK_DECODER_NOT_VERIFIED","TRANSPORT_UNRESOLVED","PROVISIONING_REJECTED","DIRECT_DECODER_JPEG_UNVERIFIED","DIRECT_DECODER_FAILED"}),
        "https_error": (result, {"TLS_ERROR","TIMEOUT","HTTP_PROTOCOL_ERROR","NETWORK_ERROR"}),
        "transport_mode": (result, {"DIRECT_DECODER","PLAYLIST_PROBE"}),
    }
    for key, (src, allowed) in choices.items():
        v = src.get(key)
        e[key] = v if isinstance(v,str) and v in allowed else "UNKNOWN"
    for key, src, lo, hi in (
        ("expiration_remaining_s",p,0,3600),
        ("https_status",result,100,599),
        ("playlist_first_https_status",result,100,599),
        ("playlist_readiness_attempts",result,1,4),
        ("playlist_readiness_elapsed_ms",result,0,60000),
        ("ffmpeg_elapsed_ms",result,0,120000),
    ):
        v=src.get(key)
        e[key]=v if type(v) is int and lo<=v<=hi else None
    e["receiver_present"] = p.get("receiver_present") is True
    e["stream_token_present"] = p.get("stream_token_present") is True
    e["playlist_valid"] = result.get("playlist_valid") is True
    return e

def _capture_for_integrated_once(payload,did,*,capture_impl=None,sequence_decoder=None,
                                 direct_fallback=False, profile=2):
    """Recurring advisory adapter: one stream, same-URL readiness, confirmed stop.

    Invoked inside calibration_sample's existing check_frame lock. Never
    opens a private diagnostic window, starts a second stream, or retries
    a request after an ambiguous outcome. By default return the original JPEG.
    An explicitly selected F12 decoder may return up to three original JPEGs
    from that same stream, without changing transport or recognition gates.
    """
    impl=_capture_and_compare if capture_impl is None else capture_impl
    samples=[]
    result={}
    kwargs={"readiness_retry":True,
            "snapshot_sink":lambda jpeg:samples.append(jpeg) if not samples else None}
    sequence=[]
    if sequence_decoder is not None:
        def decode_sequence(url, *, calibration):
            if calibration is not True or sequence:
                raise FrameDecodeError("JPEG_INVALID")
            frames=sequence_decoder(url)
            if (not isinstance(frames,tuple) or not 1<=len(frames)<=3 or any(
                    type(f) is not bytes or not 4<=len(f)<=262144 or
                    not f.startswith(b"\xff\xd8") or not f.endswith(b"\xff\xd9") or
                    jpeg_metadata(f).get("calibrated_dimensions") is not True
                    for f in frames)):
                raise FrameDecodeError("JPEG_INVALID")
            sequence.extend(frames)
            return sequence[0]
        kwargs["decoder"]=decode_sequence
    decoder_first=(sequence_decoder is not None and
                   (direct_fallback or
                    os.environ.get("FREEZER_INTEGRATED_HLS_F15_DIRECT_DECODER")=="1"))
    if decoder_first:
        kwargs["decoder_first"]=True
    transient_retry=os.environ.get("FREEZER_INTEGRATED_HLS_F13_TRANSIENT_RETRY")=="1"
    if transient_retry:
        kwargs["transient_retry"]=True
    if os.environ.get("FREEZER_INTEGRATED_HLS_F14_LATE_READINESS")=="1":
        kwargs["late_readiness"]=True
    if os.environ.get("FREEZER_INTEGRATED_HLS_F11_READY_RETRY")=="1":
        kwargs["allow_ready_expiry_retry"]=True
    try:
        impl(payload,did,profile,result,**kwargs)
    finally:
        print("INTEGRATED_HLS_EVIDENCE "+json.dumps(integrated_transport_evidence(result),separators=(",",":")),flush=True)
    if result.get("stream_cleanup_status")!="STOP_CONFIRMED":
        raise ValueError("FRAME_DECODE_FAILED")
    if decoder_first:
        # An actual direct decoder success is necessary; an absent independent
        # probe is not an HTTP success. All JPEG, dimensions, freshness,
        # alignment and digit gates still apply.
        if result.get("transport_mode")!="DIRECT_DECODER":
            raise FrameDecodeError("STREAM_FORMAT_INVALID")
    elif result.get("https_status")!=200 or result.get("playlist_valid") is not True:
        raise FrameDecodeError(integrated_playlist_failure(result,transient_retry))
    if (result.get("ffmpeg_status")!="JPEG_DECODED" or result.get("jpeg_valid") is not True
            or len(samples)!=1 or len(samples[0])!=result.get("jpeg_bytes")):
        reason=result.get("ffmpeg_status")
        raise FrameDecodeError(reason if reason in FFMPEG_FAILURES else "JPEG_INVALID")
    sample=samples[0]
    if jpeg_metadata(sample).get("calibrated_dimensions") is not True:
        raise FrameDecodeError("JPEG_INVALID")
    if sequence_decoder is not None:
        if not sequence or sequence[0]!=sample:
            raise FrameDecodeError("JPEG_INVALID")
        print("INTEGRATED_HLS_SEQUENCE frames="+str(len(sequence)),flush=True)
        return tuple(sequence)
    return sample


# F17: one additional *newly provisioned* stream only after a definitive
# provider 404, confirmed stop, and bounded admission. The existing adapter
# (including F11 readiness and F12 sequence decoding) is otherwise unchanged.
# The outer check_frame lock spans both attempts; no concurrent camera session.
def capture_for_integrated(payload,did,*,capture_impl=None,sequence_decoder=None):
    if os.environ.get("FREEZER_INTEGRATED_HLS_F17_REACQUIRE_404")!="1":
        return _capture_for_integrated_once(payload,did,capture_impl=capture_impl,
                                            sequence_decoder=sequence_decoder)
    return _f17_reacquire(payload,did,capture_impl=capture_impl,
                          sequence_decoder=sequence_decoder)


def _f17_reacquire(payload,did,*,capture_impl=None,sequence_decoder=None,
                   monotonic=None,sleeper=None):
    impl=_capture_and_compare if capture_impl is None else capture_impl
    monotonic=time.monotonic if monotonic is None else monotonic
    sleeper=time.sleep if sleeper is None else sleeper
    started=monotonic()
    evidence={}
    first_address_digest = None
    final_attempt = False
    def observe_address(digest):
        # Compare only within this bounded call. Neither URLs nor digests are logged.
        nonlocal first_address_digest
        if first_address_digest is None:
            first_address_digest = digest
        else:
            relation = "SAME" if first_address_digest == digest else "DIFFERENT"
            print("F19_REPROVISION_ADDRESS relation="+relation, flush=True)
    def observed_impl(*args,**kwargs):
        # Capture a reference to the adapter's sanitized outcome, including
        # its finally-block stop evidence; no URL, auth, or image is retained.
        evidence.clear()
        if capture_impl is None:
            kwargs["provisioning_observer"] = observe_address
            if final_attempt and os.environ.get("FREEZER_INTEGRATED_HLS_F20_STATUS", "1") == "1":
                kwargs["post_failure_status"] = True
        try:
            return impl(*args,**kwargs)
        finally:
            result=args[3]
            evidence.update({k:result.get(k) for k in (
                "https_status","https_error","playlist_valid","ffmpeg_status",
                "jpeg_valid","jpeg_bytes","stream_cleanup_status")})
    try:
        return _capture_for_integrated_once(payload,did,capture_impl=observed_impl,
                                            sequence_decoder=sequence_decoder)
    except FrameDecodeError as first:
        if not (first.reason=="UPSTREAM_NOT_FOUND"
                and evidence.get("https_status")==404
                and evidence.get("https_error") is None
                and evidence.get("playlist_valid") is False
                and evidence.get("ffmpeg_status")=="UPSTREAM_NOT_FOUND"
                and evidence.get("jpeg_valid") is False
                and evidence.get("jpeg_bytes")==0
                and evidence.get("stream_cleanup_status")=="STOP_CONFIRMED"):
            raise
        # Limit admission, not an assertion that the provider's second
        # request will finish by this time. Existing request/decoder timeouts
        # still apply. Never retry the second outcome.
        # F18 experimental cooldown: default off; preserve the F17 admission limit.
        cooldown=5 if os.environ.get("FREEZER_INTEGRATED_HLS_F18_COOLDOWN_EXPERIMENT")=="1" else 2
        if monotonic()-started+cooldown>=18:
            print("F17_REACQUIRE_SKIPPED reason=ADMISSION_BUDGET",flush=True)
            raise
        if cooldown!=2:
            print("F18_REACQUIRE_COOLDOWN seconds="+str(cooldown),flush=True)
        sleeper(cooldown)
        if monotonic()-started>=18:
            print("F17_REACQUIRE_SKIPPED reason=ADMISSION_BUDGET",flush=True)
            raise
        print("F17_REACQUIRE_START reason=CONFIRMED_404_STOPPED attempt=2",flush=True)
        final_attempt = True
        # F21: only after the proven primary 404 and confirmed cleanup.
        # Reuse the existing second-stream budget and F15 decoder contract.
        # No additional stream, URL rewrite, or relaxed image acceptance.
        direct_fallback = (sequence_decoder is not None and
                           os.environ.get("FREEZER_INTEGRATED_HLS_F21_DIRECT_FALLBACK", "1") == "1")
        if direct_fallback:
            print("F21_REACQUIRE_MODE mode=DIRECT_DECODER",flush=True)
        try:
            sample=_capture_for_integrated_once(payload,did,capture_impl=observed_impl,
                                                sequence_decoder=sequence_decoder,
                                                direct_fallback=direct_fallback)
        except Exception:
            print("F17_REACQUIRE_COMPLETE status=FAILED_NO_MORE_RETRIES",flush=True)
            raise
        print("F17_REACQUIRE_COMPLETE status=RECOVERED",flush=True)
        return sample


def capture_historical_for_integrated(payload, did, *, sequence_decoder, report,
                                      capture_impl=None, pause=None, monotonic=None,
                                      adaptive=False, profile_fallback=True):
    """F22: December 9 fixed sequence/direct FFmpeg transport, with modern gates.

    Match the historical three-attempt, 3/7-second, 20-second admission policy.
    Each new stream requires an unambiguous decoder 404 and confirmed cleanup.
    The outer check_frame lock and all F12 image/recognition gates stay intact.
    """
    if not callable(sequence_decoder):
        raise ValueError("HISTORICAL_SEQUENCE_REQUIRED")
    impl = _capture_and_compare if capture_impl is None else capture_impl
    pause = time.sleep if pause is None else pause
    monotonic = time.monotonic if monotonic is None else monotonic
    started = monotonic()
    evidence = {}
    previous_digest = None
    attempt = 1
    # Claim inside the existing exclusive check_frame capture path. Disabled
    # unless a finite experiment window is explicitly configured.
    trial = None
    if adaptive and capture_impl is None:
        from hls_screening import claim
        trial = claim()
    screen = {}
    if trial is not None:
        slot, arm = trial
        screen = dict(slot=slot, arm=arm.name, http_positive=False,
                      probes=0, ready_ms=None, last_http=None)
        print("F41_TRIAL_START slot="+str(slot)+" arm="+arm.name,flush=True)

    def observe_address(digest):
        nonlocal previous_digest
        if previous_digest is not None:
            relation = "SAME" if previous_digest == digest else "DIFFERENT"
            print("F19_REPROVISION_ADDRESS relation=" + relation, flush=True)
        previous_digest = digest

    def observed_impl(*args, **kwargs):
        evidence.clear()
        if capture_impl is None:
            kwargs["provisioning_observer"] = observe_address
            if attempt == 3 and os.environ.get("FREEZER_INTEGRATED_HLS_F20_STATUS", "1") == "1":
                kwargs["post_failure_status"] = True
        try:
            if trial is not None and attempt == 1:
                kwargs["screening"]=(arm,screen)
                kwargs["sleeper"]=pause
                kwargs["monotonic"]=monotonic
            elif adaptive and attempt == 1:
                kwargs["same_stream_retry"] = True
                if capture_impl is None:
                    kwargs["provider_readiness"] = os.environ.get("FREEZER_INTEGRATED_HLS_F40_PROVIDER_READINESS","1")=="1"
                kwargs["sleeper"] = pause
                kwargs["monotonic"] = monotonic
            return impl(*args, **kwargs)
        finally:
            result = args[3]
            evidence.update({k: result.get(k) for k in (
                "transport_mode", "https_status", "https_error", "playlist_valid",
                "ffmpeg_status", "jpeg_valid", "jpeg_bytes", "stream_cleanup_status")})
            if trial is not None and attempt == 1:
                screen.update(ffmpeg_status=evidence.get("ffmpeg_status"),
                    cleanup=evidence.get("stream_cleanup_status"),
                    jpeg_valid=evidence.get("jpeg_valid") is True)
                print("F41_TRIAL_RESULT "+json.dumps(screen,separators=(",",":")),flush=True)

    print("F22_HISTORICAL_MODE mode="+("ADAPTIVE_DIRECT_DECODER" if adaptive
          else "DIRECT_DECODER_FIXED_SEQUENCE"), flush=True)
    for attempt in (1, 2, 3):
        report.update(attempts=attempt, status="FIRST_ATTEMPT_FAILED" if attempt == 1 else "RETRY_FAILED")
        try:
            sample = _capture_for_integrated_once(
                payload, did, capture_impl=observed_impl,
                sequence_decoder=sequence_decoder, direct_fallback=True,
                profile=arm.profile if trial is not None and attempt==1 else
                        (1 if adaptive and profile_fallback and attempt==3 else 2))
        except FrameDecodeError as error:
            recoverable = ("UPSTREAM_NOT_FOUND","UPSTREAM_CONNECTION_FAILED",
                           "UPSTREAM_UNAVAILABLE","UPSTREAM_TIMEOUT") if adaptive else ("UPSTREAM_NOT_FOUND",)
            if not (attempt < 3 and error.reason in recoverable
                    and evidence.get("transport_mode") == "DIRECT_DECODER"
                    and evidence.get("https_status") is None
                    and evidence.get("https_error") is None
                    and evidence.get("playlist_valid") is False
                    and evidence.get("ffmpeg_status") == error.reason
                    and evidence.get("jpeg_valid") is False
                    and evidence.get("jpeg_bytes") == 0
                    and evidence.get("stream_cleanup_status") == "STOP_CONFIRMED"):
                raise
            delay = ((2, 4) if adaptive else (3, 7))[attempt - 1]
            # Historical budget limits admission, not the duration of an admitted decode.
            if monotonic() - started + delay >= 20:
                report["status"] = "RETRY_BUDGET_EXHAUSTED"
                raise
            pause(delay)
            if monotonic() - started >= 20:
                report["status"] = "RETRY_BUDGET_EXHAUSTED"
                raise
            print("F22_REACQUIRE_START attempt=" + str(attempt + 1) +
                  " delay_seconds=" + str(delay) +
                  " profile=" + str(1 if adaptive and profile_fallback and attempt==2 else 2), flush=True)
        else:
            report["status"] = "FIRST_ATTEMPT_SUCCEEDED" if attempt == 1 else "RETRY_SUCCEEDED"
            return sample
