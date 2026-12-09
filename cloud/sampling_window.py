"""Opt-in bounded sampler window. Default fixed sampling; no provider actions."""
import math
def sampling_mode(config,now):
    if config.get("FREEZER_SAMPLING_EXPERIMENT")!="staggered":return "fixed"
    if type(now) not in (int,float) or not math.isfinite(now):return "fixed"
    start=config.get("FREEZER_SAMPLING_START_UTC","")
    end=config.get("FREEZER_SAMPLING_END_UTC","")
    if not all(isinstance(x,str) and x.isascii() and x.isdigit() and len(x)==10 for x in (start,end)):return "fixed"
    start,end=int(start),int(end)
    if not 0<end-start<=900 or not start<=now<end:return "fixed"
    return "staggered"
