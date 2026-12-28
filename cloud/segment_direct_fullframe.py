"""Full-frame direct-view LCD location. Geometry precedes all OCR votes."""
import cv2
import numpy as np


def _ordered(points):
    p = points.reshape(4, 2).astype(np.float32)
    sums, diff = p.sum(axis=1), p[:, 0] - p[:, 1]
    ids = [int(sums.argmin()), int(diff.argmax()), int(sums.argmax()), int(diff.argmin())]
    if len(set(ids)) != 4:
        return None
    return p[ids]


def _physical_panel(frame, gray, quad):
    """Check a closed, darker display bezel and a physical negative LED row.

    Coordinates below are relative to the rectified physical display, never
    the camera image. No predicted temperatures or OCR confidence select it.
    """
    x, y, w, h = cv2.boundingRect(quad)
    if x <= 1 or y <= 1 or x+w >= frame.shape[1]-1 or y+h >= frame.shape[0]-1:
        return None
    widths = [np.linalg.norm(quad[1]-quad[0]), np.linalg.norm(quad[2]-quad[3])]
    heights = [np.linalg.norm(quad[3]-quad[0]), np.linalg.norm(quad[2]-quad[1])]
    if (min(widths) < 38 or min(heights) < 25 or
            not 1.05 <= sum(widths)/sum(heights) <= 2.25 or
            max(widths)/min(widths) > 1.4 or max(heights)/min(heights) > 1.4):
        return None
    mask = np.zeros(gray.shape, np.uint8)
    cv2.fillConvexPoly(mask, quad.astype(np.int32), 1)
    ring = cv2.dilate(mask, np.ones((9,9),np.uint8)) > mask
    if int(ring.sum()) < 100:
        return None
    panel = cv2.warpPerspective(frame, cv2.getPerspectiveTransform(
        quad, np.float32([[0,0],[159,0],[159,109],[0,109]])), (160,110))
    interior = cv2.cvtColor(panel, cv2.COLOR_BGR2GRAY)[65:100,12:148]
    darkness = float(np.median(interior))
    if darkness > 115 or float(np.median(gray[ring])) - darkness < 12:
        return None
    b,g,r = (panel[:,:,i].astype(np.int16) for i in range(3))
    red = r-g
    glow = red > 60
    # Negative temperature digits belong to the upper LED lane. The lower
    # screen has labels/icons, not another bright red numeric display.
    upper = glow[5:65,24:135]
    if upper.sum() < 200 or glow[68:105,12:148].sum() > .12 * upper.sum():
        return None
    if glow[5:65,63:94].sum()<70 or glow[5:65,94:129].sum()<45:
        return None
    # The bright narrow horizontal minus core is independently observable even
    # when red bloom joins it to the first digit. The same geometry excludes
    # the adjacent unsigned voltage and ambient numeric displays.
    core = ((r >= 205)&(g >= 145)&(b >= 115)).astype(np.uint8)
    blobs = cv2.connectedComponentsWithStats(core,connectivity=8)[2][1:]
    signs = [(int(a),int(z),int(s),int(t)) for a,z,s,t,n in blobs
             if n>=6 and 28<=a and a+s<=65 and 15<=z and z+t<=57
             and 6<=s<=27 and 2<=t<=15 and s>=1.55*t]
    if len(signs)!=1:
        return None
    a,z,s,t=signs[0]
    if glow[max(0,z-4):min(65,z+t+4),max(0,a-4):min(65,a+s+4)].sum()<22:
        return None
    if core[5:65,63:94].sum()<20 or core[5:65,94:129].sum()<10:
        return None
    # Excludes the physical minus and the Celsius label. Geometry is fixed
    # within the rectified bezel, regardless of its full-frame location.
    return panel[7:65,63:129].copy()


def _iou(a,b):
    x,y,w,h=a; X,Y,W,H=b
    area=max(0,min(x+w,X+W)-max(x,X))*max(0,min(y+h,Y+H)-max(y,Y))
    return area/(w*h+W*H-area) if area else 0.


def locate_direct(frame):
    """Return one uniquely located direct digit crop, or None on ambiguity."""
    if (not isinstance(frame,np.ndarray) or frame.shape!=(360,640,3)
            or frame.dtype!=np.uint8):
        return None
    gray=cv2.cvtColor(frame,cv2.COLOR_BGR2GRAY)
    blur=cv2.GaussianBlur(gray,(3,3),0)
    candidates=[]
    # Full image: no fixed-position camera ROI or OCR-driven candidate search.
    for low,high in ((25,75),(40,100),(60,140)):
        edges=cv2.Canny(blur,low,high)
        contours=cv2.findContours(edges,cv2.RETR_LIST,cv2.CHAIN_APPROX_SIMPLE)[0]
        for contour in contours:
            area=cv2.contourArea(contour)
            if not 500<=area<=18000:
                continue
            p=cv2.approxPolyDP(contour,.025*cv2.arcLength(contour,True),True)
            if len(p)!=4 or not cv2.isContourConvex(p):
                continue
            quad=_ordered(p)
            if quad is None:
                continue
            crop=_physical_panel(frame,gray,quad)
            if crop is None:
                continue
            box=cv2.boundingRect(quad)
            # Two contours on the same closed bezel are duplicate evidence.
            # Keep the outer one (larger quadrilateral), never select by OCR.
            overlaps=[i for i,(_,b,_,_) in enumerate(candidates) if _iou(box,b)>=.72]
            if len(overlaps)>1:
                return None
            if overlaps:
                i=overlaps[0]
                if area>candidates[i][0]:
                    candidates[i]=(area,box,crop,quad)
            else:
                candidates.append((area,box,crop,quad))
            if len(candidates)>1:
                return None
    if len(candidates)!=1:
        return None
    _,box,crop,quad=candidates[0]
    return crop,box,quad


def direct_votes(crop,sessions):
    from segment_reader import infer
    if (not isinstance(crop,np.ndarray) or crop.shape!=(58,66,3)
            or len(sessions)!=2):
        return (None,)*4
    image=cv2.resize(crop,(390,280),interpolation=cv2.INTER_CUBIC)
    gray=cv2.cvtColor(image,cv2.COLOR_BGR2GRAY)
    # Fixed bright-core plane: red-minus-blue suppresses white LED cores\n    # and exaggerates the red bloom. Green above 160 preserves the lit\n    # segment core while suppressing that bloom. Never choose preprocessing\n    # from the votes, and keep independent grayscale evidence.\n    core=np.clip((image[:,:,1].astype(np.float32)-160.)*255./95.,0,255).astype(np.uint8)\n    return tuple(infer(s,g) for s in sessions for g in (gray,core))
