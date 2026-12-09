"""Experimental native-scale digit fitting. Never an accepted monitoring reading."""
import numpy as np
from functools import lru_cache
from digit_candidate import PATTERNS
from panel_alignment import transform
from display_diagnostics import LEFT,RIGHT
def templates(w,h,s):
    yy,xx=np.indices((h*s,w*s),dtype=np.float32)
    xx=(xx+.5)/s-.5; yy=(yy+.5)/s-.5
    entries=[];labels=[]
    l=w*.25;r=w*.71;t=h*.16;m=h*.49;b=h*.81
    seg=[(l,t,r,t),(r,t,r,m),(r,m,r,b),(l,b,r,b),(l,m,l,b),(l,t,l,m),(l,m,r,m)]
    for dx in (-.5,0,.5):
      for dy in (-.5,0,.5):
       for blur in (.45,.75,1.05):
        for stroke in (.55,.85):
         x=xx-dx;y=yy-dy
         fields=[]
         for x0,y0,x1,y1 in seg:
          u=x1-x0;v=y1-y0
          k=np.clip(((x-x0)*u+(y-y0)*v)/(u*u+v*v),0,1)
          d=np.sqrt((x-x0-k*u)**2+(y-y0-k*v)**2)
          fields.append(np.exp(-.5*(np.maximum(d-stroke,0)/blur)**2))
         fields=np.array(fields)
         for digit,p in enumerate(PATTERNS):
          raw=np.max(fields[np.array(list(p))=='1'],axis=0)
          for amp in (1.,1.5,2.5,4.):
           entries.append(np.minimum(raw*amp,1).ravel());labels.append(digit)
    return np.array(entries,dtype=np.float32),np.array(labels)
bank= lru_cache(maxsize=4)(templates)
def native(a,w,s):
    if w not in (8,9) or s not in (2,3) or a.shape!=(11*s,w*s) or a.dtype!=np.uint8:raise ValueError("NATIVE_CROP_INVALID")
    v=a.ravel().astype(np.float32)
    lo,hi=np.percentile(v,[10,95])
    if hi-lo<45:return None
    v=np.clip((v-lo)/(hi-lo),0,1)
    b,l=bank(w,11,s)
    errs=np.mean((b-v)**2,axis=1)
    ranks=sorted((float(errs[l==i].min()),i) for i in range(10))
    fit,digit=ranks[0];margin=ranks[1][0]-fit
    return digit if fit<=.075 and margin>=.012 else None

def native_crop(frame,box,alignment):
    if alignment.get('status')!='ALIGNMENT_OK':raise ValueError('ALIGNMENT_FAILED')
    if frame.ndim!=2 or frame.dtype!=np.uint8 or frame.shape not in ((720,1280),(1080,1920)):raise ValueError('NATIVE_DIMENSIONS')
    s=frame.shape[1]//640
    x,y,x2,y2=box
    yy,xx=np.indices(((y2-y)*s,(x2-x)*s),dtype=float)
    pts=np.column_stack(((x+(xx.ravel()+.5)/s-.5),(y+(yy.ravel()+.5)/s-.5)))
    q=(transform(pts,tuple(alignment[k] for k in ('dx','dy','scale','angle')))+.5)*s-.5
    if not np.isfinite(q).all() or (q[:,0]<0).any() or (q[:,1]<0).any() or (q[:,0]>=frame.shape[1]-1).any() or (q[:,1]>=frame.shape[0]-1).any():raise ValueError('NATIVE_CROP_OUT_OF_FRAME')
    ix=np.floor(q[:,0]).astype(int);iy=np.floor(q[:,1]).astype(int)
    fx=q[:,0]-ix;fy=q[:,1]-iy
    values=frame[iy,ix]*(1-fx)*(1-fy)+frame[iy,ix+1]*fx*(1-fy)+frame[iy+1,ix]*(1-fx)*fy+frame[iy+1,ix+1]*fx*fy
    return np.clip(np.rint(values),0,255).astype(np.uint8).reshape(yy.shape)

def shadow_pair(frame,alignment):
    result={'status':'SHADOW_DIGIT_UNCERTAIN','candidate':None,'validated':False,'shadow_only':True}
    try:
        s=frame.shape[1]//640
        a=native(native_crop(frame,LEFT,alignment),9,s)
        b=native(native_crop(frame,RIGHT,alignment),8,s)
    except (ValueError,KeyError,IndexError):
        return result
    if a is not None and b is not None:
        result.update(status='SHADOW_CANDIDATE',candidate=10*a+b)
    return result
