"""Experimental notification intent only. No mail or camera actions."""
from dataclasses import dataclass
import math
@dataclass(frozen=True)
class State:
    last_timestamp: float = -1
    last_fingerprint: str = ''
    suspect_streak: int = 0
    incident_open: bool = False
def step(state, *, timestamp, fingerprint, fresh, old_alignment, adaptive):
    if (fresh is not True or type(timestamp) not in (float,int) or not math.isfinite(timestamp)
        or timestamp <= state.last_timestamp or not isinstance(fingerprint,str)
        or not fingerprint or fingerprint == state.last_fingerprint):
        return state, None
    located=isinstance(adaptive,dict) and adaptive.get('status')=='SHADOW_PANEL_LOCALIZED'
    distance=adaptive.get('displacement_px') if located else None
    if located and (type(distance) not in (int,float) or not math.isfinite(distance) or distance<0):
        located=False
    if not located:
        return State(timestamp,fingerprint,0,state.incident_open),None
    suspect=old_alignment!='ALIGNMENT_OK' or distance>32
    if not suspect:
        return State(timestamp,fingerprint,0,False),None
    streak=min(2,state.suspect_streak+1)
    opened=state.incident_open or streak>=2
    return State(timestamp,fingerprint,streak,opened), ('WOULD_WARN_FRAMING_CHANGE_SUSPECTED' if opened and not state.incident_open else None)
