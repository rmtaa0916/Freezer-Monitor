"""Offline geometry refinement around an existing hypothesis; no acceptance change."""
import numpy as np
from panel_alignment import plane,reference_parts,rank,transform
CENTER_DIGIT=np.array([[389.,47.]])
def refine(gray,reference,seed):
    p=plane(gray);refs=reference_parts(reference)
    uncertain=dict(status='SHADOW_GEOMETRY_UNCERTAIN',validated=False,shadow_only=True)
    if not isinstance(seed,(list,tuple)) or len(seed)!=4:return uncertain
    if any(type(v) not in (int,float) or not np.isfinite(v) for v in seed):return uncertain
    x,y,z,a=seed
    if abs(x)>144 or abs(y)>96 or not .85<=z<=1.2 or abs(a)>9:return uncertain
    x=int(round(x));y=int(round(y))
    # Local bounded translation, expanded scale/angle. Retain all three anchors.
    coarse=[(dx,dy,scale,angle) for dx in range(x-8,x+9,4) for dy in range(y-8,y+9,4)
            for scale in (.90,.94,.98,1.02,1.06,1.10,1.14,1.18)
            for angle in (-6.,-3.,0.,3.,6.) if abs(dx)<=144 and abs(dy)<=96]
    first=rank(p,refs,coarse)
    candidates=set()
    for _,(dx,dy,scale,angle),_ in first[:3]:
        for u in range(int(dx)-2,int(dx)+3):
            for v in range(int(dy)-2,int(dy)+3):
                for k in (scale-.02,scale,scale+.02):
                    for t in (angle-1.5,angle,angle+1.5):
                        if abs(u)<=144 and abs(v)<=96 and .88<=k<=1.20 and abs(t)<=7.5:
                            candidates.add((u,v,k,t))
    fine=rank(p,refs,sorted(candidates))
    score,params,anchors=max(first[:1]+fine[:1],key=lambda v:v[0])
    loc=transform(CENTER_DIGIT,params)[0]
    competitors=[r[0] for r in first+fine if np.linalg.norm(transform(CENTER_DIGIT,r[1])[0]-loc)>=4.]
    margin=score-max(competitors,default=-1.)
    # Local margin cannot establish global uniqueness. Diagnostic only.
    ok=score>=.83 and min(anchors)>=.72 and margin>=.035
    return dict(status='SHADOW_GEOMETRY_CANDIDATE' if ok else 'SHADOW_GEOMETRY_UNCERTAIN',
                validated=False,shadow_only=True,score=round(score,4),min_anchor=round(min(anchors),4),
                margin=round(margin,4),params=[round(v,4) for v in params],margin_scope='LOCAL_ONLY')
