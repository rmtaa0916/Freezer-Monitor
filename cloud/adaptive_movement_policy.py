"""Pure, serializable diagnostic policy. Not connected to alerts or live state."""
import math,re
from dataclasses import dataclass,asdict
MAX_GAP=420
MIN_GAP=60
HISTORY=12
@dataclass(frozen=True)
class State:
    profile_set: str
    last_time: float = -1.
    recent: tuple = ()
    suspect: int = 0
    stable: int = 0
    incident_open: bool = False
def finite(v):
    return type(v) in (int,float) and math.isfinite(v)
def valid_id(s,n):
    return isinstance(s,str) and re.fullmatch('[0-9a-f]{%d}'%n,s) is not None
def validate(s):
    if (not isinstance(s,State) or not valid_id(s.profile_set,64) or not finite(s.last_time)
        or s.last_time < -1 or not isinstance(s.recent,tuple) or len(s.recent)>HISTORY
        or any(not valid_id(f,16) for f in s.recent) or len(set(s.recent))!=len(s.recent)
        or type(s.suspect) is not int or not 0<=s.suspect<=2
        or type(s.stable) is not int or not 0<=s.stable<=2
        or type(s.incident_open) is not bool):
        raise ValueError('MOVEMENT_STATE_INVALID')
    return s
def restore(obj):
    if not isinstance(obj,dict) or set(obj)!=set(State.__dataclass_fields__) or not isinstance(obj['recent'],list):
        raise ValueError('MOVEMENT_STATE_INVALID')
    return validate(State(**dict(obj,recent=tuple(obj['recent']))))
def snapshot(s):
    d=asdict(validate(s));d['recent']=list(d['recent']);return d
def step(s,*,profile_set,receipt_time,camera_time,fingerprint,fresh,adaptive):
    s=validate(s)
    if (profile_set!=s.profile_set or fresh is not True or not finite(receipt_time)
        or not finite(camera_time) or not -10<=receipt_time-camera_time<=180
        or camera_time<=s.last_time or not valid_id(fingerprint,16) or fingerprint in s.recent):
        return s,None
    gap=camera_time-s.last_time
    if s.last_time>=0 and gap<MIN_GAP:return s,None
    suspect=s.suspect if 0<=gap<=MAX_GAP else 0
    stable=s.stable if 0<=gap<=MAX_GAP else 0
    distance=adaptive.get('displacement_px') if isinstance(adaptive,dict) and adaptive.get('status')=='SHADOW_PANEL_LOCALIZED' else None
    opened=s.incident_open;event=None
    if not finite(distance) or distance<0:
        suspect=stable=0
    elif distance>32:
        suspect=min(2,suspect+1);stable=0
        if suspect==2 and not opened:
            opened=True;event='WOULD_WARN_FRAMING_CHANGE_SUSPECTED'
    elif distance<=16:
        stable=min(2,stable+1);suspect=0
        if stable==2 and opened:
            opened=False;event='WOULD_REPORT_FRAMING_STABLE'
    else:
        suspect=stable=0
    return State(s.profile_set,camera_time,(s.recent+(fingerprint,))[-HISTORY:],suspect,stable,opened),event
