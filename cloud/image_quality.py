"""Advisory image metrics; no inference of physical cause or accepted reading."""
import numpy as np
from panel_alignment import plane,BOXES,POINTS,SLICES,transform
def region_metrics(region):
    a=region.astype(np.float32)
    lo,hi=np.percentile(a,[5,95])
    lap=4*a[1:-1,1:-1]-a[:-2,1:-1]-a[2:,1:-1]-a[1:-1,:-2]-a[1:-1,2:]
    return dict(mean=round(float(a.mean()),2),contrast=round(float(hi-lo),2),
                dark_pct=round(float((a<=20).mean()*100),2),
                bright_pct=round(float((a>=235).mean()*100),2),
                lap_var=round(float(lap.var()),2))
def assess(gray,alignment=None):
    p=plane(gray)
    # Exclude the timestamp overlay from scene metrics.
    scene=region_metrics(p[16:,:])
    nominal=[region_metrics(p[y:y2,x:x2]) for x,y,x2,y2 in BOXES]
    flags=[]
    if scene['dark_pct']>=80:flags.append('SCENE_MOSTLY_DARK')
    if scene['bright_pct']>=80:flags.append('SCENE_MOSTLY_BRIGHT')
    if scene['contrast']<15:flags.append('SCENE_LOW_CONTRAST')
    if scene['lap_var']<12:flags.append('SCENE_LOW_EDGE_ENERGY')
    if any(x['contrast']<15 for x in nominal):flags.append('NOMINAL_REGION_LOW_CONTRAST')
    if not flags:flags=['NO_HEURISTIC_FLAG']
    return dict(status='ADVISORY_IMAGE_METRICS',scene=scene,nominal_regions=nominal,flags=flags,validated=False)
def quality_log(gray,alignment=None):
    d=assess(gray,alignment)
    return 'CAPTURE_IMAGE_QUALITY '+' '.join(k+'='+str(v) for k,v in d['scene'].items())+' nominal_contrast='+','.join(str(x['contrast']) for x in d['nominal_regions'])+' flags='+','.join(d['flags'])
