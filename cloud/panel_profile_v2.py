"""Current framing profile, diagnostic-only. No image data or templates in Git."""
import base64,math
import numpy as np
from panel_alignment import plane,rank,transform
from digit_candidate import recognize_pair
from display_diagnostics import pixels_metrics
CENTER=(330.,150.)
BOXES=((153,94,285,215),(291,100,340,199),(412,92,503,151))
LEFT=(366,127,375,138)
RIGHT=(375,127,383,138)
GRIDS=tuple(np.array([(x,y) for y in range(y0,y1,4) for x in range(x0,x1,4)],dtype=np.float32) for x0,y0,x1,y1 in BOXES)
POINTS=np.concatenate(GRIDS)
SLICES=np.cumsum([0]+[len(g) for g in GRIDS])
TOTAL=len(POINTS)
DIGIT_CENTER=np.array([[374.,133.]])
def enroll(gray):
    p=plane(gray)
    raw=p[POINTS[:,1].astype(int),POINTS[:,0].astype(int)].tobytes()
    ref=base64.b64encode(raw).decode('ascii')
    reference_parts(ref)
    return ref
def reference_parts(ref):
    if not isinstance(ref,str) or len(ref)!=4*((TOTAL+2)//3):raise ValueError('PROFILE_REFERENCE_INVALID')
    raw=base64.b64decode(ref,validate=True)
    if len(raw)!=TOTAL:raise ValueError('PROFILE_REFERENCE_INVALID')
    t=np.frombuffer(raw,dtype=np.uint8).astype(np.float32);out=[]
    for a,b in zip(SLICES[:-1],SLICES[1:]):
        v=t[a:b];v=v-v.mean();n=np.linalg.norm(v)
        if n<9*math.sqrt(b-a):raise ValueError('PROFILE_REFERENCE_LOW_TEXTURE')
        out.append(v/n)
    return out
def locate(gray,ref):
    p=plane(gray);refs=reference_parts(ref)
    def scores(cs):return rank(p,refs,cs,points=POINTS,slices=SLICES,center=CENTER)
    coarse=[(x,y,z,a) for z in (.94,1.,1.06) for a in (-3.,0.,3.) for y in range(-32,33,4) for x in range(-32,33,4)]
    first=scores(coarse);candidates=set()
    for _,(dx,dy,z,a),_ in first[:4]:
        for aa in (a-1.5,a,a+1.5):
            for zz in (z-.03,z,z+.03):
                for y in range(int(dy)-2,int(dy)+3):
                    for x in range(int(dx)-2,int(dx)+3):
                        if abs(x)<=32 and abs(y)<=32 and .94<=zz<=1.06 and abs(aa)<=3:candidates.add((x,y,zz,aa))
    fine=scores(sorted(candidates))
    score,params,anchors=max(first[:1]+fine[:1],key=lambda r:r[0])
    loc=transform(DIGIT_CENTER,params,CENTER)[0]
    others=[r[0] for r in first+fine if np.linalg.norm(transform(DIGIT_CENTER,r[1],CENTER)[0]-loc)>=4.]
    margin=score-max(others,default=-1.)
    ok=score>=.83 and min(anchors)>=.72 and margin>=.035
    return dict(status='ALIGNMENT_OK' if ok else 'ALIGNMENT_FAILED',score=round(score,4),margin=round(margin,4),anchor_scores=[round(v,4) for v in anchors],dx=round(params[0],2),dy=round(params[1],2),scale=round(params[2],3),angle=round(params[3],2))
def crop(gray,box,alignment):
    if alignment.get('status')!='ALIGNMENT_OK':raise ValueError('PROFILE_ALIGNMENT_REQUIRED')
    x,y,x2,y2=box
    pts=np.array([(i,j) for j in range(y,y2) for i in range(x,x2)],dtype=np.float32)
    q=np.rint(transform(pts,tuple(alignment[k] for k in ('dx','dy','scale','angle')),CENTER)).astype(int)
    if not ((q[:,0]>=0)&(q[:,0]<640)&(q[:,1]>=0)&(q[:,1]<360)).all():raise ValueError('PROFILE_CROP_OUT_OF_FRAME')
    return plane(gray)[q[:,1],q[:,0]].tobytes()
def inspect(gray,ref):
    a=locate(gray,ref)
    out=dict(profile='V2',alignment=a,shadow_only=True,validated=False,reading=None)
    if a['status']=='ALIGNMENT_OK':
        l,r=crop(gray,LEFT,a),crop(gray,RIGHT,a)
        out['left']=pixels_metrics(l,9,11);out['right']=pixels_metrics(r,8,11)
        # Diagnostic hypotheses only: sign and multi-crop robustness not validated.
        out['shadow_recognition']=recognize_pair(l,r)
    return out
