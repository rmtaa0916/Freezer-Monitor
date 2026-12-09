"""Private opt-in diagnostic replay of the selected existing frame."""
import os,time
from display_diagnostics import decode_gray
from panel_profile_v2 import inspect
def observe(sample,diagnostics,config=None):
    config=os.environ if config is None else config
    ref=config.get('FREEZER_PANEL_PROFILE_V2_REFERENCE')
    if not ref or diagnostics.get('alignment',{}).get('status')!='ALIGNMENT_FAILED':
        return False
    started=time.monotonic()
    try:
        r=inspect(decode_gray(sample),ref)
        a=r['alignment'];q=r.get('shadow_recognition',{})
        print('CAPTURE_PROFILE_V2_SHADOW alignment='+a['status']+
              ' score='+str(a['score'])+' min_anchor='+str(min(a['anchor_scores']))+
              ' margin='+str(a['margin'])+' dx='+str(a['dx'])+' dy='+str(a['dy'])+
              ' recognition='+q.get('status','UNAVAILABLE')+
              ' left_contrast='+str(r.get('left',{}).get('contrast','UNKNOWN'))+
              ' right_contrast='+str(r.get('right',{}).get('contrast','UNKNOWN'))+
              ' left_white_pct='+str(r.get('left',{}).get('near_white_percent','UNKNOWN'))+
              ' right_white_pct='+str(r.get('right',{}).get('near_white_percent','UNKNOWN'))+
              ' elapsed_ms='+str(round((time.monotonic()-started)*1000,1)),flush=True)
        return True
    except Exception:
        print('CAPTURE_PROFILE_V2_SHADOW_UNAVAILABLE',flush=True)
        return False
