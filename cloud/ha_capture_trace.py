"""Bounded, opt-in timing records for the existing camera capture cycle.

No URLs, tokens, payloads, exception strings or camera data are recorded.
Tracing cannot introduce requests, retries or change capture outcomes.
"""
import contextlib
import contextvars
import functools
import json
import os
import pathlib
import stat
import time
import urllib.error

TRACE_PATH = pathlib.Path.home()/".config"/"freezer-monitor"/"ha-capture-trace.jsonl"
MAX_BYTES = 512_000
MAX_EVENTS = 64
_ACTIVE = contextvars.ContextVar("capture_trace", default=None)
STAGES = {"cycle", "retry_pending", "link_issue", "hls_get", "hls_body",
          "decode", "jpeg_ready", "stop", "session", "attempt",
          "upload", "event", "local_processing", "submit", "reuse", "cold_wait"}
KINDS = {"initial_playlist", "variant_playlist", "media_segment", "nested_unknown",
         "master", "media", "playlist_unknown", "transport_stream", "invalid"}
ERROR_TYPES = {"HTTPError", "URLError", "TimeoutError", "TimeoutExpired",
               "ValueError", "PermissionError", "OSError", "ConnectionError",
               "ConnectionRefusedError", "ConnectionResetError", "SSLError",
               "SSLCertVerificationError", "gaierror", "socket.timeout"}


def _safe_error(exc):
    kind = type(exc).__name__
    result = {"error": kind if kind in ERROR_TYPES else "other"}
    if isinstance(exc, urllib.error.HTTPError):
        if type(exc.code) is int and 100 <= exc.code <= 599:
            result["http_status"] = exc.code
    elif isinstance(exc, urllib.error.URLError):
        reason = type(exc.reason).__name__
        result["network_error"] = reason if reason in ERROR_TYPES else "other"
    return result


def note(stage, **fields):
    state = _ACTIVE.get()
    if state is None or stage not in STAGES or len(state["events"]) >= MAX_EVENTS:
        return
    try:
        event = {"stage": stage, "at_ms": round((time.monotonic()-state["start"])*1000)}
        for key, val in fields.items():
            if key in {"duration_ms","depth","session_attempt","stream_attempt","http_status","bytes","link_age_ms"} and type(val) is int and 0 <= val <= 100_000_000:
                event[key] = val
            elif key in {"requested_kind","body_kind"} and val in KINDS:
                event[key] = val
            elif key in {"error","network_error"} and val in ERROR_TYPES | {"other"}:
                event[key] = val
            elif key=="outcome" and val in {"start","ok","error"}:
                event[key]=val
        state["events"].append(event)
    except Exception:
        pass


@contextlib.contextmanager
def span(stage, **fields):
    if _ACTIVE.get() is None:
        yield
        return
    start=time.monotonic()
    note(stage,outcome="start",**fields)
    try:
        yield
    except BaseException as exc:
        note(stage,outcome="error",duration_ms=round((time.monotonic()-start)*1000),**fields,**_safe_error(exc))
        raise
    else:
        note(stage,outcome="ok",duration_ms=round((time.monotonic()-start)*1000),**fields)


def timed(stage):
    def decorate(fn):
        @functools.wraps(fn)
        def wrap(*args,**kwargs):
            with span(stage):
                return fn(*args,**kwargs)
        return wrap
    return decorate


def link_issued(issued=None):
    state=_ACTIVE.get()
    if state is not None:
        state["issued"]=time.monotonic() if issued is None else issued


def link_age_ms():
    state=_ACTIVE.get()
    if state is None or state.get("issued") is None:
        return 0
    return max(0,round((time.monotonic()-state["issued"])*1000))


@contextlib.contextmanager
def cycle(path=TRACE_PATH, *, enabled=None):
    if enabled is None:
        enabled=os.getenv("FREEZER_CAPTURE_TRACE")=="1"
    if not enabled:
        yield
        return
    state={"started_utc":int(time.time()),"start":time.monotonic(),"issued":None,"events":[]}
    token=_ACTIVE.set(state)
    try:
        with span("cycle"):
            yield
    finally:
        _ACTIVE.reset(token)
        record={"started_utc":state["started_utc"],
                "duration_ms":round((time.monotonic()-state["start"])*1000),
                "events":state["events"]}
        try:
            path=pathlib.Path(path)
            path.parent.mkdir(mode=0o700,parents=True,exist_ok=True)
            fd=os.open(path,os.O_WRONLY|os.O_CREAT|os.O_APPEND|os.O_NOFOLLOW,0o600)
            try:
                info=os.fstat(fd)
                if stat.S_ISREG(info.st_mode) and info.st_uid==os.getuid() and stat.S_IMODE(info.st_mode)==0o600:
                    raw=(json.dumps(record,separators=(",",":"))+"\n").encode()
                    if info.st_size+len(raw)>MAX_BYTES:
                        os.ftruncate(fd,0)
                    os.write(fd,raw)
            finally:
                os.close(fd)
        except Exception:
            pass
