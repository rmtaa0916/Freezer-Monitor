"""Synthetic physical-shape fixture: measure only, not real display accuracy."""
import sys,time,json
from pathlib import Path
import numpy as np,cv2
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'cloud'))
from adaptive_panel import locate
from digit_candidate import bank
cv2.setNumThreads(1)
rng=np.random.default_rng(88)
r=np.full((360,640),65,np.uint8)
r[91:215,145:503]=cv2.GaussianBlur(rng.integers(20,240,(124,358),dtype=np.uint8),(3,3),.6)
r[125:140,359:383]=60
r[132,360:365]=230
for x,w,d in ((366,9,8),(375,8,2)):
    b,l=bank(w,11);idx=np.flatnonzero(l==d)[len(np.flatnonzero(l==d))//2]
    r[127:138,x:x+w]=np.rint(60+195*b[idx]).astype(np.uint8).reshape(11,w)
f=cv2.warpAffine(r,np.float32([[1,0,70],[0,1,35]]),(640,360),borderValue=65)
t=time.monotonic();out=locate(r,f,digit_diagnostics=True);ms=round((time.monotonic()-t)*1000,1)
assert out['status']=='SHADOW_PANEL_LOCALIZED',out
q=out['digit_shadow']
assert q['reading'] is None and q['validated'] is False
print('RECTIFIED_SYNTHETIC',json.dumps({'localization':out['status'],'digit_status':q['status'],'correct_if_accepted':q['candidate']==-82 if q['candidate'] is not None else None,'accepted_crops':q.get('accepted_crops',0),'elapsed_ms':ms}))
