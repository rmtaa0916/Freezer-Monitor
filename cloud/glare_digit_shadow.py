"""Experimental censored-intensity digit fitting. No production reading."""
import numpy as np
from digit_candidate import bank
def classify_shadow(raw,w,h):
    result=dict(status='SHADOW_DIGIT_UNCERTAIN',candidate=None,validated=False,shadow_only=True)
    if (w,h) not in ((9,11),(8,11)) or not isinstance(raw,bytes) or len(raw)!=w*h:
        return result
    a=np.frombuffer(raw,dtype=np.uint8).astype(np.float32)
    sat=a>=248
    # Saturated intensity has no reliable upper bound. Refuse excessive clipping.
    result['saturated_fraction']=round(float(sat.mean()),4)
    if sat.mean()>.45 or np.count_nonzero(~sat)<40:return result
    lo,hi=np.percentile(a,[10,95])
    if hi-lo<45:return result
    v=np.clip((a-lo)/(hi-lo),0,1)
    b,labels=bank(w,h)
    # Fit all templates. A clipped pixel is only lower-bound evidence;
    # unsaturated pixels retain ordinary squared error.
    residual=b-v
    residual[:,sat]=np.minimum(b[:,sat]-np.maximum(v[sat]-.08,0),0)
    errs=np.mean(residual**2,axis=1)
    ranks=sorted((float(errs[labels==i].min()),i) for i in range(10))
    fit,digit=ranks[0];margin=ranks[1][0]-fit
    result.update(fit_error=round(fit,5),margin=round(margin,5))
    # Retain existing numeric fit and margin gates, plus clipping guard.
    if fit<=.075 and margin>=.012:
        result.update(status='SHADOW_DIGIT_CANDIDATE',candidate=digit)
    return result
