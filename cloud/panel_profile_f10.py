"""Full-frame projective localization. Private reference, advisory only."""
import base64
import hashlib
import os
import re
import cv2
import numpy as np
import panel_profile_f09 as f09
from digit_candidate import recognize_pair, bank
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


def native_digit(frame,H,box,*,wide_geometry=False):
    """Compare physical segment templates in native sensor pixels, not a second
    resampling of the low-resolution display. Strict existing fit/margin gates.
    """
    frame=_plane(frame)
    x,y,X,Y=box;w,h=X-x,Y-y
    if (w,h) not in ((9,11),(8,11)):
        raise ValueError('F10_DIGIT_DIMENSIONS')
    corners=cv2.perspectiveTransform(np.float32([[[x-.5,y-.5],[X-.5,y-.5],[X-.5,Y-.5],[x-.5,Y-.5]]]),H)[0]
    if not np.isfinite(corners).all():
        return {'status':'DIGIT_INPUT_REJECTED'}
    lo=np.floor(corners.min(0)).astype(int);hi=np.ceil(corners.max(0)).astype(int)
    if (hi-lo+1).prod()>4096 or min(lo)<0 or hi[0]>=640 or hi[1]>=360:
        return {'status':'DIGIT_INPUT_REJECTED'}
    xx,yy=np.meshgrid(np.arange(lo[0],hi[0]+1),np.arange(lo[1],hi[1]+1))
    xy=np.float32(np.stack([xx.ravel(),yy.ravel()],-1))
    try:coords=cv2.perspectiveTransform(xy[None],np.linalg.inv(H))[0]-[x,y]
    except (np.linalg.LinAlgError,cv2.error):return {'status':'DIGIT_INPUT_REJECTED'}
    a,b=coords.T
    mask=(a>=-.5)&(a<=w-.5)&(b>=-.5)&(b<=h-.5)
    a,b=a[mask],b[mask];xy=xy[mask].astype(int)
    if not 45<=len(xy)<=512:return {'status':'DIGIT_INPUT_REJECTED'}
    obs=frame[xy[:,1],xy[:,0]].astype(np.float32)
    v0,v1=np.percentile(obs,[10,95])
    if v1-v0<45:return {'status':'DIGIT_LOW_CONTRAST'}
    obs=np.clip((obs-v0)/(v1-v0),0,1)
    a=np.clip(a,0,w-1);b=np.clip(b,0,h-1)
    i=a.astype(int);j=b.astype(int);I=np.minimum(i+1,w-1);J=np.minimum(j+1,h-1)
    u=(a-i).astype(np.float32);v=(b-j).astype(np.float32)
    templates,labels=bank(w,h,True) if wide_geometry else bank(w,h);errs=[]
    for start in range(0,len(templates),256):
        t=templates[start:start+256]
        pred=t[:,j*w+i]*(1-u)*(1-v)+t[:,j*w+I]*u*(1-v)+t[:,J*w+i]*(1-u)*v+t[:,J*w+I]*u*v
        errs.extend(np.mean((pred-obs)**2,axis=1))
    err=np.asarray(errs)
    ranks=sorted((float(err[labels==d].min()),d) for d in range(10))
    fit,d=ranks[0];margin=ranks[1][0]-fit
    return {'status':'DIGIT_CANDIDATE' if fit<=.075 and margin>=.012 else 'DIGIT_AMBIGUOUS',
            'hypothesis':d,'fit_error':round(fit,5),'margin':round(margin,5),'native_pixels':len(obs)}

def geometry_rescue(primary,rectified,recompute):
    """Only a near-fit failure with agreeing hypotheses may use wider geometry.

    The alternate bank uses the same fit/margin criteria for all ten digits.
    The original native margin must already pass; low contrast, low margin,
    conflicting hypotheses and any out-of-bounds input are not rescuable.
    """
    if primary.get('status')!='DIGIT_AMBIGUOUS':
        return primary
    fit,margin=primary.get('fit_error'),primary.get('margin')
    h=primary.get('hypothesis')
    if (type(h) is not int or not 0<=h<=9 or
            type(fit) not in (int,float) or not .075<fit<=.09 or
            type(margin) not in (int,float) or not .012<=margin<=1 or
            rectified.get('hypothesis')!=h or
            rectified.get('status') not in ('DIGIT_CANDIDATE','DIGIT_AMBIGUOUS') or
            type(rectified.get('fit_error')) not in (int,float) or
            not 0<=rectified['fit_error']<=.10 or
            type(rectified.get('margin')) not in (int,float) or
            not .008<=rectified['margin']<=1):
        return primary
    alternate=recompute()
    if (alternate.get('status')=='DIGIT_CANDIDATE' and
            alternate.get('hypothesis')==h and
            type(alternate.get('fit_error')) in (int,float) and
            0<=alternate['fit_error']<=.075 and
            type(alternate.get('margin')) in (int,float) and
             .012<=alternate['margin']<=1):
        return dict(alternate,geometry='BOUNDED_WIDE_SEGMENTS')
    return primary


def reconcile_digits(rectified,native):
    # Do not let one estimator override confident disagreement. Native pixels
    # are still advisory: agreement cannot establish a validated reading.
    r=dict(rectified)
    q=native
    values=[x.get('candidate') for x in (r,q) if x.get('status')=='ADVISORY_CANDIDATE']
    if not values or len(set(values))>1:
        r.update(status='DIGIT_PAIR_UNCERTAIN',candidate=None)
    elif q.get('status')=='ADVISORY_CANDIDATE' and r.get('status')!='ADVISORY_CANDIDATE':
        # Native-only promotion requires agreement with both rectified hypotheses.
        if all(r.get(k,{}).get('hypothesis')==q.get(k,{}).get('hypothesis') for k in ('left','right')):
            r=dict(q)
    r['validated']=False
    return r

def inspect(gray,reference):
    jpeg,fallback=reference_parts(reference)
    r=cv2.imdecode(np.frombuffer(jpeg,np.uint8),cv2.IMREAD_GRAYSCALE)
    a,rect=locate(r,gray)
    if rect is None:
        if a.get('reason') in ('FEATURES_INSUFFICIENT','MATCHES_INSUFFICIENT','INLIERS_INSUFFICIENT','LANDMARK_COVERAGE_INSUFFICIENT','ANCHOR_CORRELATION_FAILED'):
            out=f09.inspect(gray,fallback)
            out['full_frame_alignment']=a
            return out
        return dict(status='CALIBRATION_ONLY',clock_candidate=clock_candidate(gray),clock_validated=False,
                    alignment=a,temperature_status='ALIGNMENT_NOT_VALIDATED',reading=None,fresh_frame_verified=False)
    out=dict(status='CALIBRATION_ONLY',clock_candidate=clock_candidate(gray),clock_validated=False,
             alignment=a,temperature_status='UNVALIDATED_F10_ADVISORY',reading=None,fresh_frame_verified=False)
    def crop(box):
        x,y,X,Y=box;return rect[y:Y,x:X].tobytes()
    rectified=recognize_pair(crop(f09.LEFT),crop(f09.RIGHT))
    H=cv2.getPerspectiveTransform(PANEL,np.float32(a['panel_quad']))
    left=native_digit(gray,H,f09.LEFT);right=native_digit(gray,H,f09.RIGHT)
    if os.environ.get('FREEZER_F16_NATIVE_GEOMETRY_ENABLED')=='1':
        left=geometry_rescue(left,rectified.get('left',{}),
                             lambda:native_digit(gray,H,f09.LEFT,wide_geometry=True))
        right=geometry_rescue(right,rectified.get('right',{}),
                              lambda:native_digit(gray,H,f09.RIGHT,wide_geometry=True))
    ok=left.get('status')==right.get('status')=='DIGIT_CANDIDATE'
    native=dict(status='ADVISORY_CANDIDATE' if ok else 'DIGIT_PAIR_UNCERTAIN',
                candidate=10*left['hypothesis']+right['hypothesis'] if ok else None,
                left=left,right=right,validated=False)
    q=reconcile_digits(rectified,native)
    out['native_recognition']=native
    sign=f09.negative_sign(crop(f09.SIGN))
    q['sign_candidate']='NEGATIVE' if sign else 'UNVERIFIED'
    if not sign:q.update(status='DIGIT_PAIR_UNCERTAIN',candidate=None)
    q['validated']=False
    out['recognition']=q
    return out
