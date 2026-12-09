"""Bounded similarity registration using private sparse control-panel templates."""
import base64
import math
import numpy as np

WIDTH,HEIGHT=640,360
CENTER=(330.,65.)
BOXES=((138,22,275,116),(297,25,352,94),(416,20,517,65))
STEP=4
# Bounded camera drift allowance; confidence/anchor/ambiguity gates stay strict.
MAX_DX,MAX_DY=32,32
GRIDS=tuple(np.array([(x,y) for y in range(y0,y1,STEP) for x in range(x0,x1,STEP)],dtype=np.float32) for x0,y0,x1,y1 in BOXES)
TOTAL=sum(len(g) for g in GRIDS)
POINTS=np.concatenate(GRIDS)
SLICES=np.cumsum([0]+[len(g) for g in GRIDS])

def plane(gray):
    if len(gray)!=WIDTH*HEIGHT: raise ValueError('ALIGNMENT_DIMENSIONS')
    return np.frombuffer(gray,dtype=np.uint8).reshape(HEIGHT,WIDTH)

def make_reference(gray):
    p=plane(gray)
    parts=[p[g[:,1].astype(int),g[:,0].astype(int)] for g in GRIDS]
    if any(a.std()<9 for a in parts): raise ValueError('REFERENCE_LOW_TEXTURE')
    return base64.b64encode(np.concatenate(parts).tobytes()).decode('ascii')

def reference_parts(reference):
    if not isinstance(reference,str) or len(reference)!=4*((TOTAL+2)//3): raise ValueError('REFERENCE_INVALID')
    raw=base64.b64decode(reference,validate=True)
    if len(raw)!=TOTAL: raise ValueError('REFERENCE_INVALID')
    t=np.frombuffer(raw,dtype=np.uint8).astype(np.float32)
    parts=[]
    for a,b in zip(SLICES[:-1],SLICES[1:]):
        v=t[a:b]; v=v-v.mean(); n=np.linalg.norm(v)
        if n<9*math.sqrt(b-a): raise ValueError('REFERENCE_LOW_TEXTURE')
        parts.append(v/n)
    return parts

def transform(points,params,center=CENTER):
    dx,dy,scale,angle=params
    theta=np.deg2rad(angle); c=np.cos(theta)*scale; s=np.sin(theta)*scale
    x=points[:,0]-center[0]; y=points[:,1]-center[1]
    return np.column_stack((center[0]+dx+c*x-s*y,center[1]+dy+s*x+c*y))

def rank(p,refs,candidates,*,points=POINTS,slices=SLICES,center=CENTER):
    out=[]
    x=points[:,0]-center[0]; y=points[:,1]-center[1]
    for start in range(0,len(candidates),128):
        q=np.asarray(candidates[start:start+128],dtype=np.float32)
        a=np.deg2rad(q[:,3]); c=(np.cos(a)*q[:,2])[:,None]; s=(np.sin(a)*q[:,2])[:,None]
        xx=center[0]+q[:,0,None]+c*x-s*y; yy=center[1]+q[:,1,None]+s*x+c*y
        valid=((xx>=0)&(xx<WIDTH-1)&(yy>=0)&(yy<HEIGHT-1)).all(axis=1)
        ix=np.floor(xx).astype(int).clip(0,WIDTH-2); iy=np.floor(yy).astype(int).clip(0,HEIGHT-2)
        fx=xx-ix; fy=yy-iy
        sample=(p[iy,ix]*(1-fx)+p[iy,ix+1]*fx)*(1-fy)+(p[iy+1,ix]*(1-fx)+p[iy+1,ix+1]*fx)*fy
        scores=[]
        for a,b,t in zip(slices[:-1],slices[1:],refs):
            v=sample[:,a:b]; v=v-v.mean(axis=1,keepdims=True); n=np.linalg.norm(v,axis=1)
            sc=np.sum(v*t,axis=1)/np.maximum(n,1e-6)
            sc=np.where(n>=5*math.sqrt(b-a),sc,-1.)
            scores.append(sc)
        scores=np.stack(scores,axis=1)
        combined=np.where(valid,scores.mean(axis=1),-1.)
        out.extend((float(score),tuple(map(float,params)),tuple(map(float,sc))) for score,params,sc in zip(combined,q,scores))
    return sorted(out,key=lambda z:z[0],reverse=True)

def locate(gray,reference):
    p=plane(gray); refs=reference_parts(reference)
    coarse=[(dx,dy,scale,angle) for scale in (.94,1.,1.06) for angle in (-3.,0.,3.) for dy in range(-MAX_DY,MAX_DY+1,4) for dx in range(-MAX_DX,MAX_DX+1,4)]
    first=rank(p,refs,coarse)
    candidates=set()
    for _,(dx,dy,scale,angle),_ in first[:4]:
        for a in (angle-1.5,angle,angle+1.5):
            for z in (scale-.03,scale,scale+.03):
                for y in range(int(dy)-2,int(dy)+3):
                    for x in range(int(dx)-2,int(dx)+3):
                        if abs(x)<=MAX_DX and abs(y)<=MAX_DY and .94<=z<=1.06 and abs(a)<=3:
                            candidates.add((x,y,z,a))
    fine=rank(p,refs,sorted(candidates))
    best=fine[0] if fine and fine[0][0]>first[0][0] else first[0]
    score,params,anchors=best
    center=np.array([[389.,47.]])
    loc=transform(center,params)[0]
    others=[r[0] for r in first+fine if np.linalg.norm(transform(center,r[1])[0]-loc)>=4.0]
    margin=score-max(others,default=-1.)
    ok=score>=.83 and min(anchors)>=.72 and margin>=.035
    return {'status':'ALIGNMENT_OK' if ok else 'ALIGNMENT_FAILED','score':round(score,4),'margin':round(margin,4),'anchor_scores':[round(a,4) for a in anchors], 'dx':round(params[0],2),'dy':round(params[1],2),'scale':round(params[2],3),'angle':round(params[3],2)}

def aligned_crop(gray,box,alignment):
    if alignment['status']!='ALIGNMENT_OK': raise ValueError('ALIGNMENT_FAILED')
    p=plane(gray); x,y,x2,y2=box
    pts=np.array([(i,j) for j in range(y,y2) for i in range(x,x2)],dtype=np.float32)
    q=transform(pts,tuple(alignment[k] for k in ('dx','dy','scale','angle')))
    q=np.rint(q).astype(int)
    if not ((q[:,0]>=0)&(q[:,0]<WIDTH)&(q[:,1]>=0)&(q[:,1]<HEIGHT)).all():raise ValueError('ALIGNMENT_OUT_OF_FRAME')
    return p[q[:,1],q[:,0]].tobytes()
