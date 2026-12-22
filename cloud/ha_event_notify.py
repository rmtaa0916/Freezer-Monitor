"""Opt-in, authenticated exact-image notification with bounded local retry."""
import hashlib
import hmac
import json
import os
import pathlib
import re
import stat
import tempfile
import time
import urllib.error
import urllib.request
from urllib.parse import urlsplit

ROOT = pathlib.Path.home() / ".config" / "freezer-monitor"
CONFIG = ROOT / "ha-event.json"
OUTBOX = ROOT / "ha-event-outbox.json"
LIMIT = 4
AGE = 120
ID_RE = re.compile(r"[0-9]{13}-[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}")
FP_RE = re.compile(r"[0-9a-f]{16}")
KEY_RE = re.compile(r"[0-9a-f]{64}")

def safe_file(path):
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW)
    with os.fdopen(fd) as f:
        st = os.fstat(f.fileno())
        if not stat.S_ISREG(st.st_mode) or st.st_uid != os.getuid() or stat.S_IMODE(st.st_mode) != 0o600:
            raise ValueError("EVENT_FILE_PERMISSIONS")
        return json.loads(f.read(16384))

def load_config():
    if os.getenv("CW_UPLOAD_EVENT_ENABLED") != "1" or not CONFIG.exists():
        return None
    cfg = safe_file(CONFIG)
    if not isinstance(cfg,dict) or set(cfg) != {"url","secret"}:
        raise ValueError("EVENT_CONFIG_INVALID")
    url = urlsplit(cfg["url"])
    if (url.scheme != "https" or url.netloc != "script.google.com" or
            not re.fullmatch(r"/macros/s/[A-Za-z0-9_-]+/exec",url.path) or url.query or url.fragment
            or not isinstance(cfg["secret"],str) or not KEY_RE.fullmatch(cfg["secret"])):
        raise ValueError("EVENT_CONFIG_INVALID")
    return cfg

def valid_event(e):
    return (isinstance(e,dict) and set(e)=={"event_id","captured_at","fingerprint"} and
            isinstance(e["event_id"],str) and ID_RE.fullmatch(e["event_id"]) and
            isinstance(e["fingerprint"],str) and FP_RE.fullmatch(e["fingerprint"]) and
            type(e["captured_at"]) is int)

def signed_event(e,secret,now):
    if not valid_event(e) or not -10<=now-e["captured_at"]<=AGE:
        raise ValueError("EVENT_STALE_OR_INVALID")
    fields = [str(e["event_id"]),str(e["captured_at"]),str(e["fingerprint"]),str(now)]
    message = "\n".join(["cw-ha-event-v1"]+fields)
    digest = hmac.new(secret.encode("ascii"),message.encode("ascii"),hashlib.sha256).hexdigest()
    return {**e,"v":1,"issued_at":now,"sig":digest}

def save_queue(rows,path):
    if len(rows)>LIMIT:
        raise ValueError("EVENT_QUEUE_TOO_LARGE")
    fd,name=tempfile.mkstemp(prefix=".ha-event-",dir=str(path.parent))
    try:
        os.fchmod(fd,0o600)
        with os.fdopen(fd,"w") as f:
            json.dump(rows,f,separators=(",",":"))
            f.flush();os.fsync(f.fileno())
        os.replace(name,path)
    finally:
        if os.path.exists(name):os.unlink(name)

def read_queue(path,now):
    rows=safe_file(path) if path.exists() else []
    if not isinstance(rows,list):
        raise ValueError("EVENT_QUEUE_INVALID")
    return [e for e in rows if valid_event(e) and -10<=now-e["captured_at"]<=AGE][-LIMIT:]

def queue_event(e,path=OUTBOX,now=None):
    now=int(time.time()) if now is None else now
    if not valid_event(e) or not -10<=now-e["captured_at"]<=AGE:
        raise ValueError("EVENT_STALE_OR_INVALID")
    rows=read_queue(path,now)
    for old in rows:
        if old["event_id"]==e["event_id"]:
            if old != e:raise ValueError("EVENT_ID_CONFLICT")
            return
    save_queue((rows+[e])[-LIMIT:],path)

class ResponseRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,req,fp,code,msg,headers,newurl):
        # Apps Script ContentService redirects to a GET response, never forward signed body.
        u=urlsplit(newurl)
        if code not in (302,303) or u.scheme!="https" or u.netloc!="script.googleusercontent.com":
            raise ValueError("EVENT_REDIRECT_REJECTED")
        return urllib.request.Request(newurl,method="GET")

OPENER=urllib.request.build_opener(urllib.request.ProxyHandler({}),ResponseRedirect())
TERMINAL={"EVENT_RECORDED","EVENT_DUPLICATE","EVENT_BUCKET_FILLED","EVENT_NO_ADVISORY","EVENT_EXPIRED"}

def deliver_one(cfg,path=OUTBOX,now=None,opener=OPENER):
    now=int(time.time()) if now is None else now
    rows=read_queue(path,now)
    if not rows:
        if path.exists():save_queue([],path)
        return "EVENT_QUEUE_EMPTY"
    e=rows[0]
    body=json.dumps(signed_event(e,cfg["secret"],now),separators=(",",":")).encode()
    req=urllib.request.Request(cfg["url"],data=body,method="POST",headers={"Content-Type":"application/json"})
    try:
        with opener.open(req,timeout=12) as r:
            if r.status!=200:return "EVENT_RETRY"
            reply=json.loads(r.read(2049))
    except (OSError,ValueError,urllib.error.URLError):
        return "EVENT_RETRY"
    if (isinstance(reply,dict) and reply.get("event_id")==e["event_id"] and
            reply.get("fingerprint")==e["fingerprint"] and reply.get("status") in TERMINAL):
        save_queue(rows[1:],path)
        return reply["status"]
    return "EVENT_RETRY"

def notify(event):
    cfg=load_config()
    if cfg is None:return
    queue_event(event)
    print("CW_UPLOAD_EVENT "+deliver_one(cfg),flush=True)

def retry_pending():
    cfg=load_config()
    if cfg is not None:print("CW_UPLOAD_EVENT "+deliver_one(cfg),flush=True)

