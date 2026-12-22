"""Full-frame shadow diagnostic for a reflected display, never an accepted reading."""
import os
import subprocess

import numpy as np
import cv2

from capture_metadata import jpeg_metadata
from digit_candidate import PATTERNS
from segment_reflected import orient_patch

# Samples lie on each of the seven segments of a normalized digit.
POINTS = ((.5,.13),(.8,.30),(.8,.71),(.5,.86),(.20,.71),(.20,.30),(.5,.5))
GUARDS = ((.5,.30),(.5,.70))
MASKS = {p: i for i, p in enumerate(PATTERNS)}
# Guard, enclosed segments, and interior band for each digit half.
HOLES = ((GUARDS[0], (0, 1, 5, 6), (.27, .42)),
         (GUARDS[1], (2, 3, 4, 6), (.62, .77)))


def _local_hole_contrast(a, band):
    """Compare an interior valley to both neighboring lit strokes."""
    h, w = a.shape
    row = a[round(h*band[0]):round(h*band[1])]
    middle = np.percentile(row[:, round(w*.34):round(w*.66)], 25)
    left = np.percentile(row[:, round(w*.14):round(w*.31)], 75)
    right = np.percentile(row[:, round(w*.69):round(w*.86)], 75)
    return min(left, right) - middle


def _holes_visible(a, mask, weakest_lit):
    contrasts = []
    for (x,y), segments, band in HOLES:
        if _level(a,x,y,.05,.05) <= weakest_lit-4:
            continue
        # The fallback is only for an enclosed segment shape. Uniform bloom
        # fails unless at least one enclosed hole has clear contrast. A second
        # hole may be flat at camera resolution, but must not be brighter than
        # its neighboring strokes.
        if not all(mask[index]=='1' for index in segments):
            return False
        contrast = _local_hole_contrast(a, band)
        if contrast < 0:
            return False
        contrasts.append(contrast)
    return not contrasts or max(contrasts) >= 3


def _is_narrow_one(a):
    """Recognize the thin seven-segment 1 when a full-frame blob is subpixel-wide."""
    h, w = a.shape
    if w > 24 or h < 30 or h / max(1, w) < 1.3:
        return False
    # The caller already found a red connected component with meaningful area,
    # then paired it with another digit and a minus sign. Keep a local signal
    # floor so a dim but coherent stroke can pass without a fixed screen ROI.
    floor = max(14, float(np.percentile(a, 95)) * .45)
    return int(np.count_nonzero(a >= floor)) >= max(24, int(a.size * .10))



def _level(a, x, y, rx=.08, ry=.07):
    h, w = a.shape
    cx, cy = round(x*w), round(y*h)
    dx, dy = max(1, round(rx*w)), max(1, round(ry*h))
    return float(np.median(a[cy-dy:cy+dy+1, cx-dx:cx+dx+1]))


def _crop(rgb, box, minimum):
    if (not isinstance(box, list) or len(box) != 4
            or any(type(v) not in (int, float) or not 0 <= v <= 1 for v in box)):
        raise ValueError('ROI_INVALID')
    x,y,X,Y = box
    h,w,_ = rgb.shape
    x,X,y,Y = round(x*w),round(X*w),round(y*h),round(Y*h)
    if X-x < minimum or Y-y < minimum or X-x > .2*w or Y-y > .35*h:
        raise ValueError('ROI_SIZE')
    r,g,b = rgb[y:Y,x:X,:].astype(np.int16).transpose(2,0,1)
    return orient_patch(r - np.maximum(g,b))


def inspect(rgb, boxes):
    """Boxes in camera order: reflected units, reflected tens, then reflected sign."""
    reject = {'status':'REFLECTION_UNCERTAIN','candidate':None,'validated':False}
    if (not isinstance(rgb,np.ndarray) or rgb.ndim!=3 or rgb.shape[2]!=3
            or rgb.dtype!=np.uint8 or not isinstance(boxes,list) or len(boxes)!=3):
        return reject
    # Require nonoverlapping, explicitly enrolled geometry, never a whole-frame hunt.
    try:
        digit_mins = [8 if (b[2]-b[0])*rgb.shape[1] < 20 else 20 for b in boxes[:2]]
        units,tens,sign = [_crop(rgb,b,m) for b,m in zip(boxes,digit_mins+[12])]
        if not boxes[0][2] <= boxes[1][0] <= boxes[1][2] <= boxes[2][0]:
            return reject
    except (ValueError,TypeError):
        return reject
    if (_level(sign,.5,.5,.17,.11) < 20
            or max(_level(sign,.5,y,.17,.08) for y in (.15,.85)) > 60):
        return reject
    digits=[]
    for a in (tens,units):
        if _is_narrow_one(a):
            digits.append(1)
            continue
        levels = [_level(a,*xy) for xy in POINTS]
        # Each bit must be clear under adjacent thresholds. Reject a red blob even
        # if all seven segments otherwise resemble 8.
        lo = max(14.,np.percentile(a,10)+12.)
        hi = max(lo+7.,float(np.percentile(a,95))*.47)
        if max(levels)<max(31,hi) or any(lo<v<hi for v in levels):
            return reject
        mask = ''.join('1' if v>=hi else '0' for v in levels)
        # Allow diffuse halo but require the holes to be dimmer than lit segments.
        if not _holes_visible(a,mask,min(v for v in levels if v>=hi)):
            return reject
        d=MASKS.get(mask)
        if d is None:
            return reject
        digits.append(d)
    value = 10*digits[0]+digits[1]
    if not value:
        return reject
    return {'status':'REFLECTION_CANDIDATE','candidate':-value,'validated':True}


def inspect_full_frame(rgb):
    """Find a red two-digit reflected display and minus sign anywhere in frame."""
    reject = {'status':'REFLECTION_UNCERTAIN','candidate':None,'validated':False}
    if (not isinstance(rgb,np.ndarray) or rgb.ndim!=3 or rgb.shape[2]!=3
            or rgb.dtype!=np.uint8 or rgb.shape[:2]!=(360,640)):
        return reject
    r,g,b = rgb.astype(np.int16).transpose(2,0,1)
    chroma = r - np.maximum(g,b)
    # Threshold color contrast, not absolute brightness, so dim red segments
    # remain visible while white/pink glare is less likely to become a digit.
    mask = (chroma > 20).astype(np.uint8)
    count,_,stats,_ = cv2.connectedComponentsWithStats(mask,8)
    digits=[]
    signs=[]
    for x,y,w,h,area in stats[1:count]:
        x,y,w,h,area=map(int,(x,y,w,h,area))
        if area > 5000:
            continue
        if 6 <= w <= 60 and 25 <= h <= 90 and area >= 140 and .12 <= w/h <= 1.5:
            digits.append((x,y,w,h,area))
        elif 12 <= w <= 55 and 3 <= h <= 24 and area >= 35 and w >= 1.15*h:
            signs.append((x,y,w,h,area))
    # Try spatially plausible pairs, without fixed image coordinates. Component
    # order is camera order: reflected units, reflected tens, reflected minus.
    for i,left in enumerate(sorted(digits)):
        x,y,w,h,_=left
        for right in sorted(digits)[i+1:]:
            X,Y,W,H,_=right
            if X <= x or abs((y+h/2)-(Y+H/2)) > max(h,H)*.28:
                continue
            nominal_width=max(w,W,min(h,H)*.7)
            if X-(x+w) > nominal_width*1.5 or abs(h-H)>max(h,H)*.45:
                continue
            for sx,sy,sw,sh,_ in signs:
                if sx <= X+W or sx-(X+W)>max(W,sw)*2.2:
                    continue
                if abs((sy+sh/2)-(Y+H/2)) > max(H,sh)*.32:
                    continue
                pad_x=max(1,min(3,round((X-(x+w))/3))); pad_y=max(3,round(min(h,H)*.12))
                def norm_box(x0,y0,x1,y1):
                    return [max(0,x0)/640,max(0,y0)/360,min(640,x1)/640,min(360,y1)/360]
                boxes=[norm_box(x-pad_x,y-pad_y,x+w+pad_x,y+h+pad_y),
                       norm_box(X-pad_x,Y-pad_y,X+W+pad_x,Y+H+pad_y),
                       norm_box(sx-3,sy-5,sx+sw+3,sy+sh+5)]
                result=inspect(rgb,boxes)
                if result['candidate'] is not None:
                    return result
    return reject


def observe(jpeg, config=None):
    config = os.environ if config is None else config
    result={'status':'REFLECTION_UNCERTAIN','candidate':None,'validated':False}
    try:
        import imageio_ffmpeg
        m=jpeg_metadata(jpeg)
        if (m.get('status'), m.get('width'), m.get('height')) != ('JPEG_DIMENSIONS_OBSERVED',640,360):
            return result
        decoded=subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(),'-nostdin','-loglevel','error',
            '-threads','1','-i','pipe:0','-frames:v','1','-threads','1',
            '-pix_fmt','rgb24','-f','rawvideo','pipe:1'],
            input=jpeg,capture_output=True,timeout=2,check=False)
        if decoded.returncode==0 and len(decoded.stdout)==640*360*3:
            rgb=np.frombuffer(decoded.stdout,dtype=np.uint8).reshape(360,640,3)
            result=inspect_full_frame(rgb)
    except Exception:
        pass
    candidate=result.get('candidate')
    value=' candidate='+str(candidate) if isinstance(candidate,int) else ''
    print('CAPTURE_REFLECTION_SHADOW status='+result['status']+value+
          ' validated='+str(result.get('validated') is True).lower(),flush=True)
    return result
