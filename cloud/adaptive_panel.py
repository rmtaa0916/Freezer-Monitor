"""Offline full-image panel localization. No temperature or camera control."""
import numpy as np
import cv2
BOXES=((153,94,285,215),(291,100,340,199),(412,92,503,151))
LANDMARK_BOXES=BOXES+((342,118,397,125),(342,141,397,172))
PANEL=np.float32([[145,91],[503,91],[503,215],[145,215]])
DIGIT=np.float32([[359,125],[383,125],[383,140],[359,140]])
def _plane(a):
    if not isinstance(a,np.ndarray) or a.shape!=(360,640) or a.dtype!=np.uint8:raise ValueError('FRAME_INVALID')
    return a
def _corr(a,b):
    a=a.astype(float).ravel();b=b.astype(float).ravel();a-=a.mean();b-=b.mean()
    n=np.linalg.norm(a)*np.linalg.norm(b)
    return float(np.dot(a,b)/n) if n>1e-6 else -1.
def frame_features(frame):
    f=_plane(frame)
    return cv2.SIFT_create(nfeatures=800,contrastThreshold=.012,edgeThreshold=12).detectAndCompute(f,None)
def locate(reference,frame,features=None,*,digit_diagnostics=False,digit_fit_diagnostics=False):
    r=_plane(reference);f=_plane(frame)
    out=dict(status='PANEL_UNCERTAIN',shadow_only=True,validated=False,reading=None)
    def fail(reason):return dict(out,reason=reason)
    mask=np.zeros_like(r)
    for x,y,X,Y in LANDMARK_BOXES:mask[y:Y,x:X]=255
    sift=cv2.SIFT_create(nfeatures=800,contrastThreshold=.012,edgeThreshold=12)
    k,d=sift.detectAndCompute(r,mask);kk,dd=frame_features(f) if features is None else features
    if d is None or dd is None or min(len(d),len(dd))<12:return fail('FEATURES_INSUFFICIENT')
    bf=cv2.BFMatcher(cv2.NORM_L2)
    forward=bf.knnMatch(d,dd,k=2);reverse=bf.knnMatch(dd,d,k=2)
    rev={m.queryIdx:m.trainIdx for pair in reverse if len(pair)==2 for m,n in [pair] if m.distance<.8*n.distance}
    good=[m for pair in forward if len(pair)==2 for m,n in [pair] if m.distance<.75*n.distance and rev.get(m.trainIdx)==m.queryIdx]
    if len(good)<12:return fail('MATCHES_INSUFFICIENT')
    p=np.float32([k[m.queryIdx].pt for m in good]);q=np.float32([kk[m.trainIdx].pt for m in good])
    H,inliers=cv2.findHomography(p,q,cv2.RANSAC,2.,maxIters=1000,confidence=.995)
    if H is None or inliers is None or not np.isfinite(H).all():return fail('GEOMETRY_INVALID')
    ok=inliers.ravel().astype(bool);ip=p[ok];iq=q[ok]
    out.update(matches=len(good),inliers=int(ok.sum()),inlier_ratio=round(float(ok.mean()),4))
    if ok.sum()<12 or ok.mean()<.65:return fail('INLIERS_INSUFFICIENT')
    if np.ptp(ip[:,0])<250 or np.ptp(ip[:,1])<55 or cv2.contourArea(cv2.convexHull(ip))<9000:return fail('LANDMARK_COVERAGE_INSUFFICIENT')
    def project(a):return cv2.perspectiveTransform(a.reshape(1,-1,2),H)[0]
    pp=project(ip);err=np.linalg.norm(pp-iq,axis=1)
    if not np.isfinite(err).all() or np.quantile(err,.9)>2.:return fail('REPROJECTION_ERROR')
    den=PANEL@H[2,:2]+H[2,2]
    if min(abs(den))<1e-6 or not (np.all(den>0) or np.all(den<0)):return fail('PROJECTIVE_POLE')
    quad=project(PANEL);digit=project(DIGIT)
    if not np.isfinite(quad).all() or not np.isfinite(digit).all():return fail('GEOMETRY_INVALID')
    if not cv2.isContourConvex(quad) or cv2.contourArea(quad,oriented=True)<=0:return fail('GEOMETRY_INVALID')
    if not ((quad[:,0]>=2)&(quad[:,0]<=637)&(quad[:,1]>=2)&(quad[:,1]<=357)).all():return fail('PANEL_OUT_OF_FRAME')
    area=cv2.contourArea(quad)/cv2.contourArea(PANEL)
    if not .5<=area<=2.0:return fail('SCALE_OUT_OF_RANGE')
    if min(np.linalg.norm(digit[(i+1)%4]-digit[i]) for i in range(4))<8:return fail('DIGIT_TOO_SMALL')
    rect=cv2.warpPerspective(f,H,(640,360),flags=cv2.INTER_LINEAR|cv2.WARP_INVERSE_MAP)
    scores=[_corr(r[y:Y,x:X],rect[y:Y,x:X]) for x,y,X,Y in BOXES]
    out.update(score=round(float(np.mean(scores)),4),anchor_scores=[round(x,4) for x in scores],reprojection_p90=round(float(np.quantile(err,.9)),3))
    if np.mean(scores)<.83 or min(scores)<.72:return fail('ANCHOR_CORRELATION_FAILED')
    delta=project(np.float32([[374,133]]))[0]-[374,133]
    result=dict(out,status='SHADOW_PANEL_LOCALIZED',reason='CANDIDATE_ONLY',displacement_px=round(float(np.linalg.norm(delta)),2),digit_quad=digit.round(2).tolist())
    if digit_diagnostics:
        from adaptive_digit_shadow import inspect_rectified
        result['digit_shadow']=inspect_rectified(rect,fit_diagnostics=digit_fit_diagnostics)
    return result
