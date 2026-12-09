"""Rectified seven-segment evidence. Offline candidate only; never a reading."""
import numpy as np
from digit_candidate import recognize_pair,classify
LEFT=(366,127,375,138)
RIGHT=(375,127,383,138)
SIGN=(359,127,366,138)
OFFSETS=((0,0),(-1,0),(1,0),(0,-1),(0,1))
def _crop(a,box,dx=0,dy=0):
    x,y,X,Y=box
    return a[y+dy:Y+dy,x+dx:X+dx]
def sign_evidence(a):
    # Test the expected horizontal minus against dark surrounding rows.
    # Missing or uncertain minus is NOT interpreted as positive temperature.
    p=_crop(a,SIGN).astype(float)
    mid=p[4:7,1:6]; surrounding=np.concatenate((p[:3].ravel(),p[8:].ravel()))
    background=float(np.median(surrounding))
    line=float(np.max(np.mean(mid,axis=1)))
    if line-background<45:return 'SIGN_UNCERTAIN'
    row=mid[np.argmax(np.mean(mid,axis=1))]
    if int(np.sum(row>=background+35))<3:return 'SIGN_UNCERTAIN'
    if np.mean(surrounding>=background+35)>.25:return 'SIGN_UNCERTAIN'
    return 'MINUS_CANDIDATE'
def crop_diagnostics(a,*,left_box=LEFT,right_box=RIGHT):
    """Offline fit diagnostics; no hypotheses, pixels or temperature values."""
    if not isinstance(a,np.ndarray) or a.dtype!=np.uint8 or a.shape!=(360,640):
        raise ValueError('INVALID_RECTIFIED_FRAME')
    for box,w in ((left_box,9),(right_box,8)):
        if not isinstance(box,(list,tuple)) or len(box)!=4 or any(type(v) is not int for v in box):
            raise ValueError('INVALID_DIGIT_BOX')
        x,y,X,Y=box
        if X-x!=w or Y-y!=11 or not 1<=x<X<=639 or not 1<=y<Y<=359:
            raise ValueError('INVALID_DIGIT_BOX')
    result=[]
    for dx,dy in OFFSETS:
        row=dict(offset=[dx,dy])
        for key,box,w in (('left',left_box,9),('right',right_box,8)):
            p=_crop(a,box,dx,dy)
            q=classify(p.tobytes(),w,11)
            lo,hi=np.percentile(p,[10,95])
            row[key]=dict(status=q['status'],contrast=round(float(hi-lo),3),
                          near_white_pct=round(float(np.mean(p>=245))*100,2),
                          **{k:q[k] for k in ('fit_error','margin') if k in q})
        result.append(row)
    return result
def inspect_rectified(a,recognizer=recognize_pair,*,fit_diagnostics=False):
    out=dict(status='DIGIT_SHADOW_UNCERTAIN',shadow_only=True,validated=False,reading=None,candidate=None)
    if not isinstance(a,np.ndarray) or a.dtype!=np.uint8 or a.shape!=(360,640):
        return dict(out,reason='INVALID_RECTIFIED_FRAME')
    if fit_diagnostics:out['crop_diagnostics']=crop_diagnostics(a)
    sign=sign_evidence(a);out['sign_status']=sign
    if sign!='MINUS_CANDIDATE':return dict(out,reason='SIGN_UNCERTAIN')
    accepted=[]
    for dx,dy in OFFSETS:
        p=_crop(a,LEFT,dx,dy);q=_crop(a,RIGHT,dx,dy)
        r=recognizer(p.tobytes(),q.tobytes())
        n=r.get('candidate')
        if r.get('status')=='ADVISORY_CANDIDATE' and type(n) is int and 0<=n<=99:
            accepted.append((dx,dy,n))
    values={n for _,_,n in accepted}
    out.update(accepted_crops=len(accepted),conflict=len(values)>1)
    if len(values)>1:return dict(out,reason='CROP_CONFLICT')
    if len(accepted)<3 or not any(x==y==0 for x,y,_ in accepted):return dict(out,reason='INSUFFICIENT_CROP_AGREEMENT')
    return dict(out,status='DIGIT_SHADOW_CANDIDATE',reason='UNVALIDATED_SINGLE_FRAME',candidate=-accepted[0][2])
def consensus(observations):
    """Independent frames in one acquisition, never reconstruct missing segments."""
    out=dict(status='DIGIT_SEQUENCE_UNCERTAIN',shadow_only=True,validated=False,reading=None,candidate=None)
    if not isinstance(observations,(list,tuple)) or not 2<=len(observations)<=3:return out
    seen=set();values=[]
    for o in observations:
        if not isinstance(o,dict):return out
        f=o.get('fingerprint')
        if not isinstance(f,str) or not f or f in seen:return dict(out,reason='DUPLICATE_FRAME')
        seen.add(f)
        if o.get('fresh') is not True or o.get('localized') is not True:return dict(out,reason='FRAME_NOT_ELIGIBLE')
        r=o.get('result',{})
        if not isinstance(r,dict):return out
        if r.get('conflict') is True or r.get('reason') in ('CROP_CONFLICT','PROFILE_DIGIT_CONFLICT'):
            return dict(out,reason='FRAME_CONFLICT')
        n=r.get('candidate')
        if r.get('status')=='DIGIT_SHADOW_CANDIDATE' and type(n) is int and -99<=n<=0:values.append(n)
    if len(set(values))>1:return dict(out,reason='FRAME_CONFLICT')
    if len(values)<2:return dict(out,reason='INSUFFICIENT_FRAME_AGREEMENT')
    return dict(out,status='DIGIT_SEQUENCE_SHADOW_CANDIDATE',reason='UNVALIDATED_SEQUENCE',candidate=values[0])
