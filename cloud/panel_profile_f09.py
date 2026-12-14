"""F09 current-framing profile. Private references; no accepted reading."""
import base64
import math
import numpy as np
from panel_alignment import plane, rank, transform
from digit_candidate import recognize_pair
from display_diagnostics import clock_candidate

PREFIX="F09:"
CENTER=(330.,65.)
# Stable panel landmarks, excluding the temperature display and live clock.
BOXES=((150,25,288,112),(320,20,353,73),(425,20,514,60))
GRIDS=tuple(np.array([(x,y) for y in range(y0,y1,4) for x in range(x0,x1,4)],dtype=np.float32)
            for x0,y0,x1,y1 in BOXES)
POINTS=np.concatenate(GRIDS)
SLICES=np.cumsum([0]+[len(g) for g in GRIDS])
TOTAL=len(POINTS)
LEFT=(388,32,397,43)
RIGHT=(396,32,404,43)
SIGN=(381,32,388,43)

def reference_parts(reference):
    if not isinstance(reference,str) or not reference.startswith(PREFIX):
        raise ValueError("F09_REFERENCE_INVALID")
    encoded=reference[len(PREFIX):]
    if len(encoded)!=4*((TOTAL+2)//3):
        raise ValueError("F09_REFERENCE_INVALID")
    raw=base64.b64decode(encoded,validate=True)
    if len(raw)!=TOTAL:raise ValueError("F09_REFERENCE_INVALID")
    a=np.frombuffer(raw,dtype=np.uint8).astype(np.float32)
    out=[]
    for i,j in zip(SLICES[:-1],SLICES[1:]):
        v=a[i:j];v=v-v.mean();n=np.linalg.norm(v)
        if n<9*math.sqrt(j-i):raise ValueError("F09_REFERENCE_LOW_TEXTURE")
        out.append(v/n)
    return out

def enroll(gray):
    p=plane(gray)
    ref=PREFIX+base64.b64encode(p[POINTS[:,1].astype(int),POINTS[:,0].astype(int)].tobytes()).decode("ascii")
    reference_parts(ref)
    return ref

def locate(gray,reference):
    p=plane(gray);refs=reference_parts(reference)
    def scores(cs):return rank(p,refs,cs,points=POINTS,slices=SLICES,center=CENTER)
    coarse=[(x,y,s,a) for s in (.94,1.,1.06) for a in (-3.,0.,3.)
            for y in range(-24,25,4) for x in range(-24,25,4)]
    first=scores(coarse);cs=set()
    for _,(dx,dy,s,a),_ in first[:4]:
        for aa in (a-1.5,a,a+1.5):
            for ss in (s-.03,s,s+.03):
                for y in range(int(dy)-2,int(dy)+3):
                    for x in range(int(dx)-2,int(dx)+3):
                        if abs(x)<=24 and abs(y)<=24 and .94<=ss<=1.06 and abs(aa)<=3:
                            cs.add((x,y,ss,aa))
    fine=scores(sorted(cs))
    score,params,anchors=max(first[:1]+fine[:1],key=lambda r:r[0])
    center=np.array([[396.,37.]])
    xy=transform(center,params,CENTER)[0]
    others=[r[0] for r in first+fine if np.linalg.norm(transform(center,r[1],CENTER)[0]-xy)>=4.]
    margin=score-max(others,default=-1.)
    ok=score>=.83 and min(anchors)>=.72 and margin>=.035
    return dict(status="ALIGNMENT_OK" if ok else "ALIGNMENT_FAILED",score=round(score,4),
                margin=round(margin,4),anchor_scores=[round(v,4) for v in anchors],
                dx=params[0],dy=params[1],scale=round(params[2],3),angle=params[3],profile="F09")

def crop(gray,box,a):
    if a["status"]!="ALIGNMENT_OK":raise ValueError("F09_ALIGNMENT_REQUIRED")
    x,y,X,Y=box
    pts=np.array([(i,j) for j in range(y,Y) for i in range(x,X)],dtype=np.float32)
    q=np.rint(transform(pts,tuple(a[k] for k in ("dx","dy","scale","angle")),CENTER)).astype(int)
    if not ((q[:,0]>=0)&(q[:,0]<640)&(q[:,1]>=0)&(q[:,1]<360)).all():raise ValueError("ALIGNMENT_OUT_OF_FRAME")
    return plane(gray)[q[:,1],q[:,0]].tobytes()

def negative_sign(raw):
    if not isinstance(raw,bytes) or len(raw)!=77:return False
    p=np.frombuffer(raw,dtype=np.uint8).reshape(11,7).astype(float)
    middle=p[4:6,2:5];top=p[:3,2:5];bottom=p[7:,2:5]
    # A bright horizontal bar, with no bright vertical continuation.
    return bool(middle.min()>=180 and middle.mean()-max(top.mean(),bottom.mean())>=55
                and max(top.max(),bottom.max())<middle.mean()-25)

def inspect(gray,reference):
    a=locate(gray,reference)
    out=dict(status="CALIBRATION_ONLY",clock_candidate=clock_candidate(gray),clock_validated=False,
             alignment=a,temperature_status="ALIGNMENT_NOT_VALIDATED",reading=None,fresh_frame_verified=False)
    if a["status"]!="ALIGNMENT_OK":return out
    q=recognize_pair(crop(gray,LEFT,a),crop(gray,RIGHT,a))
    sign=negative_sign(crop(gray,SIGN,a))
    q["sign_candidate"]="NEGATIVE" if sign else "UNVERIFIED"
    # No accepted magnitude when the sign or either digit is ambiguous.
    if not sign:
        q.update(status="DIGIT_PAIR_UNCERTAIN",candidate=None)
    q["validated"]=False
    out.update(recognition=q,temperature_status="UNVALIDATED_F09_ADVISORY")
    return out
