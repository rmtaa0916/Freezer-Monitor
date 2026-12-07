"""Read-only session readiness and advisory camera timestamp age checks."""
import json
import time
from datetime import datetime,timedelta,timezone
from cloud_oauth_bootstrap import SESSION_SCOPE
from session_vault import unseal

def session_readiness(data,key,now=None):
    now=int(time.time()) if now is None else now
    try:
        rev=data["revision"]
        p=json.loads(unseal(data["envelope"],key,SESSION_SCOPE,rev))
        if p.get("region")!="sg" or any(type(p.get(k)) is not int for k in ("obtained_at","expires_in")):
            raise ValueError()
        if not 0<p["expires_in"]<=31536000 or p["obtained_at"]>now+60:
            raise ValueError()
        remaining=p["obtained_at"]+p["expires_in"]-now
        renew_in=p["obtained_at"]+int(p["expires_in"]*.7)-now
        return {"status":"SESSION_EXPIRED" if remaining<=0 else ("RENEWAL_DUE" if renew_in<=0 else "SESSION_NOT_DUE"),
                "revision":rev,"expires_in_seconds":max(0,remaining),"renewal_due_in_seconds":max(0,renew_in),
                "renewal_performed":False}
    except Exception:
        return {"status":"SESSION_STATUS_UNAVAILABLE","renewal_performed":False}

def parse_clock(value):
    if not isinstance(value,str) or len(value)!=25:
        raise ValueError("CLOCK_INVALID")
    dt=datetime.fromisoformat(value)
    if dt.utcoffset()!=timedelta(hours=8) or dt.isoformat()!=value:
        raise ValueError("CLOCK_INVALID")
    return dt.timestamp()

def freshness_candidate(value,started,finished,previous=None):
    # Saved-image reanalysis must not be confused with a current camera request.
    if started is None or finished is None:
        return {"status":"SAVED_SAMPLE_ONLY","verified":False}
    try:
        if not 0<=finished-started<=120:
            raise ValueError()
        frame=parse_clock(value)
        prior=parse_clock(previous) if previous is not None else None
    except (ValueError,TypeError,OverflowError):
        return {"status":"CLOCK_UNREADABLE_OR_INVALID","verified":False}
    age=round(finished-frame,1)
    status="CLOCK_AGE_CANDIDATE_OK"
    if frame>finished+10:status="CLOCK_IN_FUTURE"
    elif frame<started-180 or age>180:status="CLOCK_STALE"
    elif prior is not None and frame<=prior:status="CLOCK_NOT_ADVANCING"
    return {"status":status,"age_seconds":age,"verified":False}
