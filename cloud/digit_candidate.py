"""Advisory fit of physical seven-segment shapes to tiny, clipped display pixels."""
from functools import lru_cache
import numpy as np

PATTERNS=('1111110','0110000','1101101','1111001','0110011','1011011','1011111','1110000','1111111','1111011')

@lru_cache(maxsize=4)
def bank(w,h,wide_geometry=False):
    if (w,h) not in ((9,11),(8,11)) or type(wide_geometry) is not bool:
        raise ValueError("DIGIT_DIMENSIONS")
    yy,xx=np.indices((h,w),dtype=float)
    entries=[]; labels=[]
    for dx in (-.5,0,.5):
        for dy in (-.5,0,.5):
            for blur in (.55,.85,1.15):
                for stroke in (.6,.9):
                    for slant in (-.08,0,.08):
                        x=xx-dx-slant*(yy-5); y=yy-dy
                        # Bounded physical geometry, applied equally to all ten digits.
                        # Keep the original bank unchanged for the primary classifier.
                        for lf,rf in (((.25,.71),(.25,.78),(.30,.71),(.30,.78)) if wide_geometry else ((.25,.71),)):
                            l=w*lf; r=w*rf; t=h*.16; m=h*.49; b=h*.81
                            segs=[(l,t,r,t),(r,t,r,m),(r,m,r,b),(l,b,r,b),(l,m,l,b),(l,t,l,m),(l,m,r,m)]
                            fields=[]
                            for x0,y0,x1,y1 in segs:
                                ux=x1-x0; uy=y1-y0
                                a=np.clip(((x-x0)*ux+(y-y0)*uy)/(ux*ux+uy*uy),0,1)
                                dist=np.sqrt((x-x0-a*ux)**2+(y-y0-a*uy)**2)
                                fields.append(np.exp(-.5*(np.maximum(dist-stroke,0)/blur)**2))
                            fields=np.array(fields)
                            for d,pat in enumerate(PATTERNS):
                                v=np.max(fields[np.array(list(pat))=='1'],axis=0)
                                for amp in (1.,1.5,2.5,4.):
                                    entries.append(np.minimum(v*amp,1).ravel()); labels.append(d)
    return np.array(entries,dtype=np.float32),np.array(labels)

def classify(raw,w,h):
    if (w,h) not in ((9,11),(8,11)) or len(raw)!=w*h:
        return {"status":"DIGIT_INPUT_REJECTED"}
    a=np.frombuffer(raw,dtype=np.uint8).astype(np.float32)
    lo,hi=np.percentile(a,[10,95])
    if hi-lo<45:
        return {"status":"DIGIT_LOW_CONTRAST"}
    a=np.clip((a-lo)/(hi-lo),0,1)
    b,labels=bank(w,h)
    err=np.mean((b-a)**2,axis=1)
    ranks=sorted((float(err[labels==i].min()),i) for i in range(10))
    fit,digit=ranks[0]; margin=ranks[1][0]-fit
    return {"status":"DIGIT_CANDIDATE" if fit<=.075 and margin>=.012 else "DIGIT_AMBIGUOUS",
            "hypothesis":digit,"fit_error":round(fit,5),"margin":round(margin,5)}

def recognize_pair(left,right):
    a=classify(left,9,11); b=classify(right,8,11)
    ok=a["status"]==b["status"]=="DIGIT_CANDIDATE"
    return {"status":"ADVISORY_CANDIDATE" if ok else "DIGIT_PAIR_UNCERTAIN",
            "candidate":a["hypothesis"]*10+b["hypothesis"] if ok else None,
            "left":a,"right":b,"validated":False}
