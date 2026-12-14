"""Full-frame projective localization. Private reference, advisory only."""
import base64
import hashlib
import re
import cv2
import numpy as np
import panel_profile_f09 as f09
from digit_candidate import recognize_pair
from display_diagnostics import clock_candidate

PREFIX = "F10:"
MAX_REFERENCE_BYTES = 32768
# Coordinates describe the reference ONLY, not a search area in a new frame.
PANEL = np.float32([[175,20],[493,20],[493,90],[175,90]])
DIGITS = np.float32([[381,32],[404,32],[404,43],[381,43]])
BOXES = f09.BOXES

def reference_parts(value):
    if not isinstance(value,str) or not value.startswith(PREFIX) or len(value)>48000:
        raise ValueError('F10_REFERENCE_INVALID')
    parts=value.split(':',3)
    if len(parts)!=4 or not re.fullmatch(r'[0-9a-f]{64}',parts[1]):
        raise ValueError('F10_REFERENCE_INVALID')
    try:
        jpeg=base64.b64decode(parts[2],validate=True)
    except (ValueError,TypeError):
        raise ValueError('F10_REFERENCE_INVALID') from None
    if not 4<=len(jpeg)<=MAX_REFERENCE_BYTES or hashlib.sha256(jpeg).hexdigest()!=parts[1]:
        raise ValueError('F10_REFERENCE_HASH_MISMATCH')
    from capture_metadata import jpeg_metadata
    meta=jpeg_metadata(jpeg)
    if (meta.get('width'),meta.get('height'))!=(640,360):
        raise ValueError('F10_REFERENCE_DIMENSIONS')
    fallback='F09:'+parts[3]
    f09.reference_parts(fallback)
    return jpeg,fallback

def _plane(value):
    if isinstance(value,bytes) and len(value)==640*360:
        value=np.frombuffer(value,dtype=np.uint8).reshape(360,640)
    if not isinstance(value,np.ndarray) or value.shape!=(360,640) or value.dtype!=np.uint8:
        raise ValueError('F10_FRAME_INVALID')
    return value

def _corr(a,b):
    a=a.astype(float).ravel();b=b.astype(float).ravel();a-=a.mean();b-=b.mean()
    n=np.linalg.norm(a)*np.linalg.norm(b)
    return float(np.dot(a,b)/n) if n>1e-6 else -1.

def locate(reference,frame):
    r=_plane(reference);f=_plane(frame)
    out=dict(status='ALIGNMENT_FAILED',profile='F10',method='FULL_FRAME_PROJECTIVE')
    def fail(reason):return dict(out,reason=reason),None
    # Static reference landmarks. Exclude changing temperature and auxiliary LEDs.
    mask=np.zeros_like(r);mask[15:123,145:515]=255
    mask[27:47,376:410]=0;mask[58:78,429:482]=0
    sift=cv2.SIFT_create(nfeatures=1400,contrastThreshold=.008,edgeThreshold=12)
    k,d=sift.detectAndCompute(r,mask)
    kk,dd=sift.detectAndCompute(f,None)
    if d is None or dd is None or min(len(d),len(dd))<12:return fail('FEATURES_INSUFFICIENT')
    bf=cv2.BFMatcher(cv2.NORM_L2)
    def ratios(pairs,limit):
        return [p[0] for p in pairs if len(p)==2 and p[0].distance<limit*p[1].distance]
    reverse={m.queryIdx:m.trainIdx for m in ratios(bf.knnMatch(dd,d,k=2),.8)}
    good=[m for m in ratios(bf.knnMatch(d,dd,k=2),.75) if reverse.get(m.trainIdx)==m.queryIdx]
    if len(good)<12:return fail('MATCHES_INSUFFICIENT')
    p=np.float32([k[m.queryIdx].pt for m in good]);q=np.float32([kk[m.trainIdx].pt for m in good])
    H,inliers=cv2.findHomography(p,q,cv2.RANSAC,2.,maxIters=1000,confidence=.995)
    if H is None or inliers is None or not np.isfinite(H).all():return fail('GEOMETRY_INVALID')
    ok=inliers.ravel().astype(bool);ip=p[ok];iq=q[ok]
    out.update(inliers=int(ok.sum()),matches=len(good),inlier_ratio=round(float(ok.mean()),4))
    if ok.sum()<12 or ok.mean()<.65:return fail('INLIERS_INSUFFICIENT')
    if np.ptp(ip[:,0])<145 or np.ptp(ip[:,1])<35 or cv2.contourArea(cv2.convexHull(ip))<3200:
        return fail('LANDMARK_COVERAGE_INSUFFICIENT')
    def project(a):return cv2.perspectiveTransform(a.reshape(1,-1,2),H)[0]
    err=np.linalg.norm(project(ip)-iq,axis=1)
    if not np.isfinite(err).all() or np.quantile(err,.9)>2:return fail('REPROJECTION_ERROR')
    den=PANEL@H[2,:2]+H[2,2]
    if min(abs(den))<1e-6 or not (np.all(den>0) or np.all(den<0)):return fail('PROJECTIVE_POLE')
    quad=project(PANEL);digits=project(DIGITS)
    if not np.isfinite(quad).all() or not np.isfinite(digits).all() or not cv2.isContourConvex(quad) or cv2.contourArea(quad,oriented=True)<=0:
        return fail('GEOMETRY_INVALID')
    if not ((quad[:,0]>=2)&(quad[:,0]<=637)&(quad[:,1]>=2)&(quad[:,1]<=357)).all():return fail('PANEL_OUT_OF_FRAME')
    area=cv2.contourArea(quad)/cv2.contourArea(PANEL)
    if not .35<=area<=3.:return fail('SCALE_OUT_OF_RANGE')
    if min(np.linalg.norm(digits[2]-digits[1]),np.linalg.norm(digits[3]-digits[0]))<8:
        return fail('DIGITS_TOO_SMALL')
    rect=cv2.warpPerspective(f,H,(640,360),flags=cv2.INTER_LINEAR|cv2.WARP_INVERSE_MAP)
    scores=[_corr(r[y:Y,x:X],rect[y:Y,x:X]) for x,y,X,Y in BOXES]
    shift=project(np.float32([[396,37]]))[0]-[396,37]
    out.update(score=round(float(np.mean(scores)),4),anchor_scores=[round(s,4) for s in scores],
               reprojection_p90=round(float(np.quantile(err,.9)),3),displacement_px=round(float(np.linalg.norm(shift)),2),
               panel_quad=quad.round(2).tolist(),digit_quad=digits.round(2).tolist())
    if np.mean(scores)<.83 or min(scores)<.72:return fail('ANCHOR_CORRELATION_FAILED')
    return dict(out,status='ALIGNMENT_OK',reason='FULL_FRAME_LOCALIZED'),rect

def inspect(gray,reference):
    jpeg,fallback=reference_parts(reference)
    r=cv2.imdecode(np.frombuffer(jpeg,np.uint8),cv2.IMREAD_GRAYSCALE)
    a,rect=locate(r,gray)
    if rect is None:
        out=f09.inspect(gray,fallback)
        out['full_frame_alignment']=a
        return out
    out=dict(status='CALIBRATION_ONLY',clock_candidate=clock_candidate(gray),clock_validated=False,
             alignment=a,temperature_status='UNVALIDATED_F10_ADVISORY',reading=None,fresh_frame_verified=False)
    def crop(box):
        x,y,X,Y=box;return rect[y:Y,x:X].tobytes()
    q=recognize_pair(crop(f09.LEFT),crop(f09.RIGHT))
    sign=f09.negative_sign(crop(f09.SIGN))
    q['sign_candidate']='NEGATIVE' if sign else 'UNVERIFIED'
    if not sign:q.update(status='DIGIT_PAIR_UNCERTAIN',candidate=None)
    q['validated']=False
    out['recognition']=q
    return out
