"""Bounded shadow diagnostics on existing frames; never modifies acceptance."""
import time
from display_diagnostics import decode_gray
from adaptive_alignment_shadow import shadow_search
def observe(sample,diagnostics,reference):
    if reference is None or diagnostics.get('alignment',{}).get('status')!='ALIGNMENT_FAILED':
        return
    # Search only once on the selected existing image. No provider action.
    started=time.monotonic()
    try:
        result=shadow_search(decode_gray(sample),reference)
        params=result['params']
        print('CAPTURE_SHADOW_GEOMETRY status='+result['status']+
              ' score='+str(result['score'])+' min_anchor='+str(result['min_anchor'])+
              ' margin='+str(result['margin'])+' dx='+str(params[0])+' dy='+str(params[1])+
              ' scale='+str(params[2])+' angle='+str(params[3])+
              ' elapsed_ms='+str(round((time.monotonic()-started)*1000,1)),flush=True)
    except Exception:
        print('CAPTURE_SHADOW_GEOMETRY_UNAVAILABLE',flush=True)
