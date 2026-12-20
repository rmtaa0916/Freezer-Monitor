"""Due-only token renewal, with no automatic retry after an uncertain exchange."""
import json
import hashlib
from collections import OrderedDict
import re
import threading
import time
from urllib.parse import urlsplit
from cloud_oauth_bootstrap import SESSION_SCOPE, REGION
from session_vault import seal,unseal
from monitor_readiness import session_readiness
from mi_home_cli.core.oauth import OAuthClient

LOCK=threading.Lock()
ATTEMPTED=OrderedDict()
MAX_ATTEMPTS=64
def upstream_refresh(payload):
    with OAuthClient(REGION,redirect_url=payload["redirect"],timeout=20) as client:
        return client.refresh(payload["refresh_token"])

def renew_if_due(data,key,refresh=upstream_refresh,now=None,allow_refresh=True):
    now=int(time.time()) if now is None else now
    if not isinstance(data,dict) or set(data)!={"revision","envelope","request_id"}:
        raise ValueError("RENEWAL_REQUEST_REJECTED")
    rid=data["request_id"]
    if not isinstance(rid,str) or not re.fullmatch(r"[0-9a-fA-F-]{36}",rid):
        raise ValueError("RENEWAL_REQUEST_REJECTED")
    rev=data["revision"]
    if type(rev) is not int or not 1<=rev<2147483647:
        raise ValueError("RENEWAL_REQUEST_REJECTED")
    base={"request_id":rid,"revision":rev,"monitoring_enabled":False,"renewal_performed":False}
    status=session_readiness(data,key,now)
    if status["status"]=="SESSION_NOT_DUE":
        return {**base,"status":"RENEWAL_NOT_DUE","expires_in_seconds":status["expires_in_seconds"],"renewal_due_in_seconds":status["renewal_due_in_seconds"]}
    if status["status"]!="RENEWAL_DUE":
        return {**base,"status":"REAUTHORIZATION_REVIEW_REQUIRED"}
    if not allow_refresh:
        return {**base,"status":"RENEWAL_APPROVAL_REQUIRED"}
    try:
        p=json.loads(unseal(data["envelope"],key,SESSION_SCOPE,rev))
        if not all(isinstance(p.get(k),str) and p[k] for k in ("access_token","refresh_token","device_id","redirect")):
            raise ValueError()
        u=urlsplit(p["redirect"])
        if (u.scheme,u.netloc)!=("http","homeassistant.local:8123") or not u.path.startswith("/api/webhook/") or u.query or u.fragment:
            raise ValueError()
    except Exception:
        return {**base,"status":"REAUTHORIZATION_REVIEW_REQUIRED"}
    if not LOCK.acquire(blocking=False):
        return {**base,"status":"RENEWAL_BUSY"}
    try:
        # In-process replay guard keyed by refresh token; caller journal is required across restarts.
        fingerprint=hashlib.sha256(p["refresh_token"].encode()).hexdigest()
        if fingerprint in ATTEMPTED:
            return {**base,'status':'RENEWAL_OUTCOME_UNCERTAIN'}
        ATTEMPTED[fingerprint]=True
        while len(ATTEMPTED)>MAX_ATTEMPTS:
            ATTEMPTED.popitem(last=False)
        token=refresh(p)
        if not all(isinstance(x,str) and x for x in (token.access_token,token.refresh_token)):
            raise ValueError()
        if type(token.expires_in) is not int or not 0<token.expires_in<=31536000 or type(token.obtained_at) is not int or not now-60<=token.obtained_at<=now+120:
            raise ValueError()
        new={**p,"access_token":token.access_token,"refresh_token":token.refresh_token,"obtained_at":token.obtained_at,"expires_in":token.expires_in}
        envelope=seal(json.dumps(new,separators=(",",":")).encode(),key,SESSION_SCOPE,rev+1)
        return {**base,"status":"SESSION_RENEWED","revision":rev+1,"envelope":envelope,"renewal_performed":True,
                "expires_in_seconds":token.expires_in,"renewal_due_in_seconds":int(token.expires_in*.7)}
    except Exception:
        # Upstream may have rotated credentials despite an incomplete response.
        return {**base,"status":"RENEWAL_OUTCOME_UNCERTAIN"}
    finally:
        LOCK.release()
