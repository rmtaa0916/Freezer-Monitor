"""Read-only, fixed-field geometry diagnostics; no recognition policy changes."""
import math
def alignment_summary(diagnostic):
    a=diagnostic.get('alignment',{}) if isinstance(diagnostic,dict) else {}
    if not isinstance(a,dict) or a.get('status') not in ('ALIGNMENT_OK','ALIGNMENT_FAILED'):
        return None
    keys=('score','margin','dx','dy','scale','angle')
    out={}
    for k in keys:
        v=a.get(k)
        if type(v) not in (int,float) or not math.isfinite(v) or abs(v)>1000:return None
        out[k]=v
    anchors=a.get('anchor_scores')
    if not isinstance(anchors,list) or len(anchors)!=3 or any(type(x) not in (int,float) or not math.isfinite(x) or abs(x)>1.001 for x in anchors):return None
    out['min_anchor']=min(anchors)
    out['boundary']=int(abs(out['dx'])>=32 or abs(out['dy'])>=32)
    # The logged values are rounded by locate; gates themselves are unchanged.
    out['status']=a['status']
    return 'CAPTURE_ALIGNMENT '+ ' '.join(k+'='+str(out[k]) for k in ('status',)+keys+('min_anchor','boundary'))
