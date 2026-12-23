"""Bounded, opt-in timing records for the existing camera capture cycle.

No URLs, tokens, payloads, exception strings or camera data are recorded.
Tracing cannot introduce requests, retries or change capture outcomes.
"""
import contextlib
import contextvars
import functools
import fcntl
import gzip
import hashlib
import json
import os
import pathlib
import re
import stat
import tempfile
import time
import uuid
import urllib.error
import zlib
from urllib.parse import urlsplit

TRACE_PATH = pathlib.Path.home()/".config"/"freezer-monitor"/"ha-capture-trace.jsonl"
# Preserve the existing active JSONL name for live-tail readers. Archive
# complete sanitized cycles in bounded compressed shards on rotation.
MAX_BYTES = 512_000
MAX_EVENTS = 256
MAX_RECORD_BYTES = 256 * 1024
RETENTION_SECONDS = 7 * 24 * 60 * 60
MAX_TOTAL_BYTES = 64 * 1024 * 1024
MAX_READ_RECORDS = 100_000
_ACTIVE = contextvars.ContextVar("capture_trace", default=None)
STAGES = {"cycle", "retry_pending", "link_issue", "hls_get", "hls_body",
          "decode", "jpeg_ready", "stop", "session", "attempt",
          "upload", "event", "local_processing", "submit", "reuse", "cold_wait", "vendor_action", "cold_ready"}
KINDS = {"initial_playlist", "variant_playlist", "media_segment", "nested_unknown",
         "master", "media", "playlist_unknown", "transport_stream", "invalid"}
ERROR_TYPES = {"HTTPError", "URLError", "TimeoutError", "TimeoutExpired",
               "ValueError", "PermissionError", "OSError", "ConnectionError",
               "ConnectionRefusedError", "ConnectionResetError", "SSLError",
               "SSLCertVerificationError", "gaierror", "socket.timeout"}


def relay_node(url):
    """Return only the allowlisted Singapore relay identifier, never a full URL."""
    try:
        parsed = urlsplit(url)
        match = re.fullmatch(r"(sg[0-9]{1,4})[.]livestreaming[.]io[.]mi[.]com",
                             parsed.hostname or "")
        if parsed.scheme == "https" and not parsed.username and not parsed.password and match:
            return match.group(1)
    except (TypeError, ValueError, AttributeError):
        pass
    return None


def response_age_seconds(headers):
    """Read only bounded HTTP Age, not arbitrary response headers."""
    try:
        value = headers.get("Age")
        if isinstance(value, str) and re.fullmatch(r"[0-9]{1,8}", value):
            return int(value)
    except Exception:
        pass
    return None


def _safe_error(exc):
    kind = type(exc).__name__
    result = {"error": kind if kind in ERROR_TYPES else "other"}
    if isinstance(exc, urllib.error.HTTPError):
        if type(exc.code) is int and 100 <= exc.code <= 599:
            result["http_status"] = exc.code
        age = response_age_seconds(exc.headers)
        if age is not None:
            result["response_age_seconds"] = age
    elif isinstance(exc, urllib.error.URLError):
        reason = type(exc.reason).__name__
        result["network_error"] = reason if reason in ERROR_TYPES else "other"
    return result


def note(stage, **fields):
    state = _ACTIVE.get()
    if state is None or stage not in STAGES:
        return
    if len(state["events"]) >= MAX_EVENTS:
        state["events_dropped"] += 1
        # Keep a terminal cycle marker even at the diagnostic event cap.
        if stage == "cycle" and fields.get("outcome") in {"ok","error"}:
            state["events"].pop()
        else:
            return
    try:
        event = {"stage": stage, "at_ms": round((time.monotonic()-state["start"])*1000)}
        if stage == "session":
            # Do not associate a failed replacement START with the old relay.
            state["relay_node"] = None
            state["issued"] = None
            state["vendor_expiry_available"] = False
        if stage in {"attempt", "reuse", "hls_get", "hls_body", "decode", "jpeg_ready"}:
            if state.get("relay_node") is not None:
                event["relay_node"] = state["relay_node"]
                # The currently installed helper returns URL only. Do not infer
                # vendor expiry or ready status from a successful START.
                event["vendor_expiry"] = "available" if state.get("vendor_expiry_available") else "not_exposed"
                event["vendor_readiness"] = "not_exposed"
        for key, val in fields.items():
            if key in {"duration_ms","depth","session_attempt","stream_attempt","http_status","bytes","link_age_ms","response_age_seconds"} and type(val) is int and 0 <= val <= 100_000_000:
                event[key] = val
            elif key in {"requested_kind","body_kind"} and val in KINDS:
                event[key] = val
            elif key in {"error","network_error"} and val in ERROR_TYPES | {"other"}:
                event[key] = val
            elif key=="outcome" and val in {"start","ok","error"}:
                event[key]=val
            elif stage=="cold_ready" and key=="ready_delay_ms" and type(val) is int and val in {5000,15000}:
                event[key]=val
            elif stage=="vendor_action":
                if key=="vendor_action" and val in {"start","stop"}:event[key]=val
                elif key=="vendor_code" and (val is None or type(val) is int and abs(val)<=1000000):event[key]=val
                elif key in {"vendor_action_ms","vendor_helper_tail_ms","vendor_out_count"} and type(val) is int and 0<=val<=1000000:event[key]=val
                elif key=="vendor_out_shape" and val in {"list","absent","other"}:event[key]=val
                elif key in {"vendor_action_raised","vendor_first_https","vendor_out2_present","vendor_out3_present","vendor_out4_present"} and type(val) is bool:event[key]=val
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


def link_issued(issued=None, *, url=None, vendor_expiry_available=False):
    state=_ACTIVE.get()
    if state is not None:
        state["issued"]=time.monotonic() if issued is None else issued
        state["relay_node"]=relay_node(url)
        state["vendor_expiry_available"]=vendor_expiry_available is True


def link_age_ms():
    state=_ACTIVE.get()
    if state is None or state.get("issued") is None:
        return 0
    return max(0,round((time.monotonic()-state["issued"])*1000))



# The archive boundary is a second, strict allowlist. Old or corrupt active
# files are parsed and sanitized; raw lines are never copied into archives.
_NUMERIC_FIELDS = {"at_ms","duration_ms","depth","session_attempt","stream_attempt",
                   "http_status","bytes","link_age_ms","response_age_seconds"}
_OUTCOMES = {"start","ok","error"}

def _safe_int(value, maximum=100_000_000):
    return type(value) is int and 0 <= value <= maximum

def _safe_enum(value, allowed):
    return type(value) is str and value in allowed

def _sanitize_record(record):
    if not isinstance(record,dict):
        return None
    started,duration,events = (record.get(k) for k in ("started_utc","duration_ms","events"))
    if not (_safe_int(started,253402300799) and _safe_int(duration)
            and isinstance(events,list)):
        return None
    clean = []
    dropped = record.get("events_dropped",0)
    dropped = dropped if _safe_int(dropped) else 0
    dropped += max(0,len(events)-MAX_EVENTS)
    for e in events[:MAX_EVENTS]:
        if (not isinstance(e,dict) or not _safe_enum(e.get("stage"),STAGES)
                or not _safe_int(e.get("at_ms"))):
            dropped += 1
            continue
        item = {"stage":e["stage"]}
        for key,value in e.items():
            if key in _NUMERIC_FIELDS and _safe_int(value):
                item[key] = value
            elif key in {"requested_kind","body_kind"} and _safe_enum(value,KINDS):
                item[key] = value
            elif key in {"error","network_error"} and _safe_enum(value,ERROR_TYPES | {"other"}):
                item[key] = value
            elif key == "outcome" and _safe_enum(value,_OUTCOMES):
                item[key] = value
            elif key == "relay_node" and type(value) is str and re.fullmatch(r"sg[0-9]{1,4}",value):
                item[key] = value
            elif key=="vendor_expiry" and _safe_enum(value,{"available","not_exposed"}):
                item[key]=value
            elif key=="vendor_readiness" and value=="not_exposed":
                item[key]=value
            elif e["stage"]=="cold_ready" and key=="ready_delay_ms" and type(value) is int and value in {5000,15000}:
                item[key]=value
            elif e["stage"]=="vendor_action":
                if key=="vendor_action" and _safe_enum(value,{"start","stop"}):item[key]=value
                elif key=="vendor_code" and (value is None or type(value) is int and abs(value)<=1000000):item[key]=value
                elif key in {"vendor_action_ms","vendor_helper_tail_ms","vendor_out_count"} and _safe_int(value,1000000):item[key]=value
                elif key=="vendor_out_shape" and _safe_enum(value,{"list","absent","other"}):item[key]=value
                elif key in {"vendor_action_raised","vendor_first_https","vendor_out2_present","vendor_out3_present","vendor_out4_present"} and type(value) is bool:item[key]=value
        clean.append(item)
    # A worker can catch a failed submit inside a successful outer cycle.
    # Preserve these outcomes independently; never infer delivery from cycle OK.
    outcome = next((e["outcome"] for e in reversed(clean)
                    if e["stage"]=="submit" and e.get("outcome") in {"ok","error"}),None)
    cycle_outcome = next((e["outcome"] for e in reversed(clean)
                          if e["stage"]=="cycle" and e.get("outcome") in {"ok","error"}),None)
    result = {"started_utc":started,"duration_ms":duration,"events":clean,
              "events_dropped":min(dropped,100_000_000),
              "capture_outcome":{"ok":"delivered","error":"failed"}.get(outcome,"unknown"),
              "cycle_outcome":cycle_outcome or "unknown"}
    # New UUIDs distinguish same-second cycles. Legacy records get a stable
    # identity from sanitized metadata only, never from an image or URL.
    ident = record.get("cycle_id")
    if type(ident) is not str or not re.fullmatch(r"[0-9a-f]{32}",ident):
        ident = hashlib.sha256(_encode(result)).hexdigest()[:32]
    result["cycle_id"] = ident
    for key in ("archives_evicted_age","archives_evicted_cap"):
        value=record.get(key)
        if _safe_int(value) and value:
            result[key]=value
    return result

def _encode(record):
    return (json.dumps(record,separators=(",",":"),sort_keys=True,allow_nan=False)+"\n").encode("ascii")

def _private_stat(info):
    return (stat.S_ISREG(info.st_mode) and info.st_uid==os.getuid()
            and stat.S_IMODE(info.st_mode)==0o600 and info.st_nlink==1)

def _open_private(path, flags):
    fd = os.open(path,flags|os.O_NOFOLLOW,0o600)
    try:
        if not _private_stat(os.fstat(fd)):
            raise PermissionError("TRACE_FILE_PERMISSIONS")
    except BaseException:
        os.close(fd)
        raise
    return fd

def _directory_guard(directory):
    info=directory.lstat()
    if (not stat.S_ISDIR(info.st_mode) or info.st_uid!=os.getuid()
            or stat.S_IMODE(info.st_mode)!=0o700):
        raise PermissionError("TRACE_DIRECTORY_PERMISSIONS")

def _sync_directory(directory):
    fd=os.open(directory,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW)
    try: os.fsync(fd)
    finally: os.close(fd)

def _archive_files(path):
    pattern=re.compile(re.escape(path.name)+r"\.archive\.([0-9]{12})\.([0-9]{12})\.[0-9a-f]{32}\.jsonl\.gz")
    matches=[]
    for p in path.parent.iterdir():
        m=pattern.fullmatch(p.name)
        if m:
            try: info=p.lstat()
            except FileNotFoundError: continue
            if _private_stat(info):
                low,high=map(int,m.groups())
                if low<=high:
                    matches.append((high,low,p,info.st_size))
    return sorted(matches,key=lambda x:(x[0],x[1],x[2].name))

def _prune_archives(path, cutoff, budget):
    files=_archive_files(path)
    total=sum(x[3] for x in files)
    aged=capped=0
    for high,_,p,size in files:
        if high<cutoff or total>budget:
            try:
                p.unlink()
                if high<cutoff: aged+=1
                else: capped+=1
            except FileNotFoundError:
                pass
            total-=size
    return aged,capped

def _cleanup_temps(path):
    # Only our exact private temporary names; lock holder owns rotation.
    pattern=re.compile(re.escape(path.name)+r"\.rotating\.[A-Za-z0-9_]+\.tmp")
    for p in path.parent.iterdir():
        if pattern.fullmatch(p.name):
            try:
                if _private_stat(p.lstat()):
                    p.unlink()
            except FileNotFoundError:
                pass

def _read_lines(stream, byte_limit):
    """Bound decompressed input; skip malformed or oversized complete lines."""
    remain=byte_limit
    skipping=False
    while remain>0:
        line=stream.readline(min(MAX_RECORD_BYTES+1,remain))
        if not line:
            break
        remain-=len(line)
        if skipping or len(line)>MAX_RECORD_BYTES:
            skipping=not line.endswith(b"\n")
            continue
        try:
            record=_sanitize_record(json.loads(line))
        except (ValueError,TypeError,UnicodeError,RecursionError):
            continue
        if record is not None:
            yield record

def _active_records(fd, size):
    # Every healthy active shard fits this bound. A corrupt oversized legacy
    # file is salvaged from its bounded tail; never copy arbitrary raw bytes.
    limit=MAX_BYTES+MAX_RECORD_BYTES
    start=max(0,size-limit)
    os.lseek(fd,start,os.SEEK_SET)
    with os.fdopen(os.dup(fd),"rb") as stream:
        if start:
            discarded=stream.readline(min(MAX_RECORD_BYTES+1,limit))
            # If the first partial record is oversized, keep skipping until
            # the next newline without exceeding the active read bound.
            while discarded and not discarded.endswith(b"\n") and limit>len(discarded):
                limit-=len(discarded)
                discarded=stream.readline(min(MAX_RECORD_BYTES+1,limit))
            limit-=len(discarded)
        yield from _read_lines(stream,max(0,limit))

def _archive_budget():
    # Reserve sufficient space for the largest healthy active JSONL shard
    # and its next bounded record. The compressed temporary file counts
    # against the archive budget BEFORE it is created.
    reserve=MAX_BYTES+MAX_RECORD_BYTES+64*1024
    return max(0,MAX_TOTAL_BYTES-reserve)

def _archive_read_limit():
    # Sanitizing compact legacy records can add IDs and outcome metadata.
    return 5*(MAX_BYTES+MAX_RECORD_BYTES)

def _rotate(path, fd, size, cutoff, now):
    records=[r for r in _active_records(fd,size)
             if cutoff<=r["started_utc"]<=now+86400]
    aged=capped=0
    if records:
        payload=b"".join(_encode(record) for record in records)
        if len(payload)>_archive_read_limit():
            raise OSError("TRACE_ARCHIVE_INPUT_LIMIT")
        # Compress in memory first, then make room for exact compressed size.
        # Moderate compression minimizes CPU; no raw-data temporary file.
        compressed=gzip.compress(payload,compresslevel=3,mtime=0)
        if len(compressed)>_archive_budget():
            raise OSError("TRACE_ARCHIVE_SIZE_LIMIT")
        aged,capped=_prune_archives(path,cutoff,_archive_budget()-len(compressed))
        low=min(r["started_utc"] for r in records)
        high=max(r["started_utc"] for r in records)
        target=path.with_name(f"{path.name}.archive.{low:012d}.{high:012d}.{uuid.uuid4().hex}.jsonl.gz")
        tmp_fd,tmp_name=tempfile.mkstemp(prefix=path.name+".rotating.",suffix=".tmp",dir=path.parent)
        try:
            with os.fdopen(tmp_fd,"wb") as out:
                out.write(compressed)
                out.flush()
                os.fsync(out.fileno())
            os.replace(tmp_name,target)
            _sync_directory(path.parent)
        finally:
            try: os.unlink(tmp_name)
            except FileNotFoundError: pass
    # Only truncate AFTER the sanitized archive is committed. A crash after
    # rename but before truncation can duplicate cycles, never erase them.
    os.ftruncate(fd,0)
    os.fsync(fd)
    return aged,capped

def _write_all(fd, data):
    view=memoryview(data)
    while view:
        count=os.write(fd,view)
        if count<=0:
            raise OSError("TRACE_SHORT_WRITE")
        view=view[count:]

def _persist_record(path, record):
    path=pathlib.Path(path)
    record=_sanitize_record(record)
    if record is None:
        return
    raw=_encode(record)
    if len(raw)>MAX_RECORD_BYTES:
        return
    path.parent.mkdir(mode=0o700,parents=True,exist_ok=True)
    _directory_guard(path.parent)
    lock=_open_private(path.with_name(path.name+".lock"),os.O_WRONLY|os.O_CREAT)
    try:
        # One production owner normally writes. Never delay capture for a
        # concurrent trace writer; any contention fails closed for tracing.
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        fd=_open_private(path,os.O_RDWR|os.O_CREAT|os.O_APPEND)
        try:
            now=int(time.time())
            cutoff=now-RETENTION_SECONDS
            _cleanup_temps(path)
            aged,capped=_prune_archives(path,cutoff,_archive_budget())
            info=os.fstat(fd)
            size=info.st_size
            if size and (size+len(raw)>MAX_BYTES or
                         int(info.st_mtime)//86400!=now//86400 or
                         os.pread(fd,1,size-1)!=b"\n"):
                a,c=_rotate(path,fd,size,cutoff,now)
                aged+=a
                capped+=c
            if aged:
                record["archives_evicted_age"]=aged
            if capped:
                record["archives_evicted_cap"]=capped
            raw=_encode(record)
            if len(raw)>MAX_RECORD_BYTES:
                return
            _write_all(fd,raw)
            os.fsync(fd)
        finally:
            os.close(fd)
    finally:
        os.close(lock)

def iter_cycles(path=TRACE_PATH, *, since=None, until=None):
    """Read retained cycles from legacy/current active JSONL and gzip shards.

    Default window is the last seven days; caller can explicitly bound it.
    Returned records are sanitized and deduplicated by cycle_id. The byte
    cap takes priority if unusual capture volume exhausts the disk budget.
    This is an eventually consistent reader, not a transaction snapshot:
    a second archive scan covers rotation between active and archive reads.
    """
    path=pathlib.Path(path)
    since=int(time.time())-RETENTION_SECONDS if since is None else since
    until=int(time.time()) if until is None else until
    seen=set()
    visited=set()
    def allow(record):
        if not since<=record["started_utc"]<=until or record["cycle_id"] in seen:
            return False
        if len(seen)>=MAX_READ_RECORDS:
            raise RuntimeError("TRACE_READ_RECORD_LIMIT")
        seen.add(record["cycle_id"])
        return True
    def archived():
        try:
            items=_archive_files(path)
        except (OSError,PermissionError):
            return
        for high,low,p,_ in items:
            if p in visited or high<since or low>until:
                continue
            visited.add(p)
            try:
                fd=_open_private(p,os.O_RDONLY)
                with os.fdopen(fd,"rb") as raw:
                    with gzip.GzipFile(fileobj=raw,mode="rb") as zipped:
                        for record in _read_lines(zipped,_archive_read_limit()):
                            if allow(record):
                                yield record
            except (OSError,EOFError,ValueError,TypeError,zlib.error):
                continue
    try:
        _directory_guard(path.parent)
    except (OSError,PermissionError):
        return
    yield from archived()
    try:
        fd=_open_private(path,os.O_RDONLY)
    except OSError:
        fd=None
    if fd is not None:
        try:
            for record in _active_records(fd,os.fstat(fd).st_size):
                if allow(record):
                    yield record
        finally:
            os.close(fd)
    yield from archived()


@contextlib.contextmanager
def cycle(path=TRACE_PATH, *, enabled=None):
    if enabled is None:
        enabled=os.getenv("FREEZER_CAPTURE_TRACE")=="1"
    if not enabled:
        yield
        return
    state={"started_utc":int(time.time()),"start":time.monotonic(),"issued":None,
           "events":[],"events_dropped":0}
    token=_ACTIVE.set(state)
    try:
        with span("cycle"):
            yield
    finally:
        _ACTIVE.reset(token)
        record={"started_utc":state["started_utc"],
                "duration_ms":round((time.monotonic()-state["start"])*1000),
                "events":state["events"],"events_dropped":state["events_dropped"]}
        try:
            record["cycle_id"]=uuid.uuid4().hex
            _persist_record(path,record)
        except Exception:
            # Diagnostics must not change the capture or its exception.
            pass
