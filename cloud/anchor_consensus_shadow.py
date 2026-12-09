"""Independent sparse-marker localization, offline only.
Uses NumPy FFT convolution for masked normalized cross-correlation.
No temperature, provider action, or production alignment policy changes.
"""
import numpy as np
from panel_alignment import plane,reference_parts,GRIDS,rank,transform
def marker_peaks(p,grid,ref,limit=4):
    # Sparse reference has samples at calibrated points, not interpolated pixels.
    x0,y0=grid.min(axis=0).astype(int)
    xy=grid.astype(int)-[x0,y0]
    w,h=xy.max(axis=0)+1
    mask=np.zeros((h,w));template=np.zeros((h,w))
    mask[xy[:,1],xy[:,0]]=1
    template[xy[:,1],xy[:,0]]=ref
    shape=(p.shape[0]+h-1,p.shape[1]+w-1)
    image=p.astype(float)
    def correlate(a,k):
        v=np.fft.irfft2(np.fft.rfft2(a,s=shape)*np.fft.rfft2(k[::-1,::-1],s=shape),s=shape)
        return v[h-1:p.shape[0],w-1:p.shape[1]]
    n=len(ref)
    mean=correlate(image,mask)
    square=correlate(image*image,mask)
    norm=np.sqrt(np.maximum(0.,square-mean*mean/n))
    score=np.where(norm>=5*np.sqrt(n),correlate(image,template)/np.maximum(norm,1e-8),-1.)
    # Restrict search to a bounded translation window; all pixels must fit.
    ys,xs=np.indices(score.shape)
    score[(abs(xs-x0)>144)|(abs(ys-y0)>96)]=-1.
    peaks=[]
    for _ in range(limit):
        y,x=np.unravel_index(np.argmax(score),score.shape)
        v=float(score[y,x])
        if v<.65:break
        peaks.append((int(x-x0),int(y-y0),v))
        score[max(0,y-4):y+5,max(0,x-4):x+5]=-1.
    return peaks
def search(gray,reference):
    p=plane(gray);refs=reference_parts(reference)
    peaks=[marker_peaks(p,g,r) for g,r in zip(GRIDS,refs)]
    # Require two distinct anchors to propose a common translation.
    proposals=set()
    for i,a in enumerate(peaks):
        for b in peaks[i+1:]:
            for x,y,_ in a:
                for u,v,_ in b:
                    if abs(x-u)<=3 and abs(y-v)<=3:
                        proposals.add((round((x+u)/2),round((y+v)/2)))
    candidates={(x+dx,y+dy,s,a) for x,y in proposals for dx in (-3,-2,-1,0,1,2,3) for dy in (-3,-2,-1,0,1,2,3) for s in (.97,1.,1.03) for a in (-1.5,0.,1.5) if abs(x+dx)<=144 and abs(y+dy)<=96}
    if not candidates:return dict(status='SHADOW_GEOMETRY_UNCERTAIN',validated=False,shadow_only=True,marker_counts=[len(x) for x in peaks])
    ranked=rank(p,refs,sorted(candidates))
    score,params,anchors=ranked[0]
    loc=transform(np.array([[389.,47.]]),params)[0]
    others=[v[0] for v in ranked if np.linalg.norm(transform(np.array([[389.,47.]]),v[1])[0]-loc)>=4.]
    margin=score-max(others,default=-1.)
    # Margin is scoped to independently proposed translations; not sufficient
    # for production acceptance. Existing three-anchor thresholds retained.
    close=[r for r in ranked if score-r[0]<=.0002 and np.linalg.norm(transform(np.array([[389.,47.]]),r[1])[0]-loc)>1.]
    ok=score>=.83 and min(anchors)>=.72 and margin>=.035 and not close
    return dict(status='SHADOW_GEOMETRY_CANDIDATE' if ok else 'SHADOW_GEOMETRY_UNCERTAIN',validated=False,shadow_only=True,score=round(score,4),min_anchor=round(min(anchors),4),margin=round(margin,4),params=list(params),marker_counts=[len(x) for x in peaks])
