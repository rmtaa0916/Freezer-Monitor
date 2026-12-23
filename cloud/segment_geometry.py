"""Display registration from the Coldwatch direct panel experiment."""
import cv2
import numpy as np

SCREEN=np.array([[702,693],[772,683],[779,723],[708,733]],np.float32)
QUAD=(SCREEN-[84,367])/[902,507]*[640,360]
PATCH=(420,217,505,282)


def rectify(frame, reference, *, diagnostics=None):
    """Register the LCD bezel, then warp its display window to a fixed plane."""
    if (not isinstance(frame,np.ndarray) or not isinstance(reference,np.ndarray)
            or frame.shape!=(360,640,3) or reference.shape!=frame.shape
            or frame.dtype!=np.uint8 or reference.dtype!=np.uint8):
        if diagnostics is not None:
            diagnostics['reason'] = 'GEOMETRY'
        return None,'GEOMETRY'
    x,y,X,Y=PATCH
    ref=cv2.cvtColor(reference,cv2.COLOR_BGR2GRAY)[y:Y,x:X]
    gray=cv2.cvtColor(frame,cv2.COLOR_BGR2GRAY)
    neighborhood=gray[y-25:Y+25,x-32:X+32]
    mask=np.full(ref.shape,255,np.uint8)
    mask[14:49,19:69]=0
    best=None
    for scale in (.92,.96,1.,1.04,1.08):
        templ=cv2.resize(ref,None,fx=scale,fy=scale)
        valid=cv2.resize(mask,(templ.shape[1],templ.shape[0]),interpolation=cv2.INTER_NEAREST)
        scores=cv2.matchTemplate(neighborhood,templ,cv2.TM_CCORR_NORMED,mask=valid)
        scores=np.nan_to_num(scores,nan=-1.,posinf=-1.,neginf=-1.)
        _,score,_,origin=cv2.minMaxLoc(scores)
        if best is None or score>best[0]:best=(score,scale,origin,templ.shape[:2])
    score,scale,(ox,oy),(th,tw)=best
    boundary = (ox==0 or oy==0 or ox>=neighborhood.shape[1]-tw
                or oy>=neighborhood.shape[0]-th)
    if diagnostics is not None:
        diagnostics.update(score=round(float(score),4), scale=float(scale),
                           origin=[int(ox),int(oy)], boundary=bool(boundary),
                           reason=('BEZEL_SCORE' if score<.94 else
                                   'BEZEL_BOUNDARY' if boundary else 'ALIGNED'))
    if score<.94 or boundary:
        return None,'BEZEL_UNCERTAIN'
    quad=((QUAD-[x,y])*scale+[x-32+ox,y-25+oy]).astype(np.float32)
    matrix=cv2.getPerspectiveTransform(quad,np.float32([[0,0],[139,0],[139,79],[0,79]]))
    return cv2.warpPerspective(frame,matrix,(140,80),flags=cv2.INTER_CUBIC),'ALIGNED'
