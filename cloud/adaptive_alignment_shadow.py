"""Offline expanded translation search. Never substitutes for live alignment."""
import numpy as np
from panel_alignment import plane,reference_parts,rank,transform
def shadow_search(gray,reference):
    p=plane(gray);refs=reference_parts(reference)
    # Bounded search with unchanged similarity gates. Only shadow evidence.
    coarse=[(x,y,s,0.) for s in (.94,1.,1.06) for y in range(-48,49,4) for x in range(-80,81,4)]
    first=rank(p,refs,coarse)
    candidates=set()
    for _,(dx,dy,scale,angle),_ in first[:4]:
        for a in (-1.5,0.,1.5):
            for z in (scale-.03,scale,scale+.03):
                for y in range(int(dy)-2,int(dy)+3):
                    for x in range(int(dx)-2,int(dx)+3):
                        if abs(x)<=80 and abs(y)<=48 and .94<=z<=1.06:candidates.add((x,y,z,a))
    fine=rank(p,refs,sorted(candidates))
    best=max(first[:1]+fine[:1],key=lambda v:v[0])
    score,params,anchors=best
    center=np.array([[389.,47.]])
    loc=transform(center,params)[0]
    other=[r[0] for r in first+fine if np.linalg.norm(transform(center,r[1])[0]-loc)>=4.]
    margin=score-max(other,default=-1.)
    eligible=score>=.83 and min(anchors)>=.72 and margin>=.035
    return dict(status='SHADOW_GEOMETRY_CANDIDATE' if eligible else 'SHADOW_GEOMETRY_UNCERTAIN',score=round(score,4),min_anchor=round(min(anchors),4),margin=round(margin,4),params=list(params),validated=False,shadow_only=True)
