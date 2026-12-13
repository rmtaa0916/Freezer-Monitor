"""Offline shadow geometry for the R90 source. Never accepts a temperature or freshness."""
import cv2
import numpy as np

REFERENCE_SIZE = (640, 360)
TARGET_SIZE = (1024, 600)
ANCHORS = ((138,22,275,116), (297,25,352,94), (416,20,517,65))
PANEL = np.float32([[138,20],[517,20],[517,116],[138,116]])
DIGITS = np.float32([[381,41],[398,41],[398,52],[381,52]])

def _corr(a,b):
    a,b = a.astype(np.float32).ravel(), b.astype(np.float32).ravel()
    a-=a.mean();b-=b.mean()
    n=np.linalg.norm(a)*np.linalg.norm(b)
    return float(a@b/n) if n>1e-6 else -1.

def locate_native(reference, frame):
    out={'status':'SHADOW_GEOMETRY_UNCERTAIN','validated':False,'reading':None,'fresh_frame_verified':False}
    def fail(reason):return dict(out,reason=reason)
    for a,size in ((reference,REFERENCE_SIZE),(frame,TARGET_SIZE)):
        if not isinstance(a,np.ndarray) or a.dtype!=np.uint8 or a.shape!=(size[1],size[0]):return fail('DIMENSIONS_INVALID')
    mask=np.zeros_like(reference)
    for x,y,X,Y in ANCHORS:mask[y:Y,x:X]=255
    sift=cv2.SIFT_create(nfeatures=1000,contrastThreshold=.012,edgeThreshold=12)
    k,d=sift.detectAndCompute(reference,mask);kk,dd=sift.detectAndCompute(frame,None)
    if d is None or dd is None or min(len(d),len(dd))<12:return fail('FEATURES_INSUFFICIENT')
    bf=cv2.BFMatcher(cv2.NORM_L2)
    def ratio(a,b,t):return {m.queryIdx:m.trainIdx for pair in bf.knnMatch(a,b,k=2) if len(pair)==2 for m,n in [pair] if m.distance<t*n.distance}
    f=ratio(d,dd,.75);rev=ratio(dd,d,.8)
    good=[(a,b) for a,b in f.items() if rev.get(b)==a]
    if len(good)<12:return fail('MATCHES_INSUFFICIENT')
    p=np.float32([k[a].pt for a,b in good]);q=np.float32([kk[b].pt for a,b in good])
    H,im=cv2.findHomography(p,q,cv2.RANSAC,3.2,maxIters=1200,confidence=.995)
    if H is None or im is None or not np.isfinite(H).all():return fail('HOMOGRAPHY_INVALID')
    ok=im.ravel().astype(bool);ip,iq=p[ok],q[ok]
    out.update(inliers=int(ok.sum()),inlier_ratio=round(float(ok.mean()),3))
    if ok.sum()<12 or ok.mean()<.65:return fail('INLIERS_INSUFFICIENT')
    counts=[int(((ip[:,0]>=x)&(ip[:,0]<X)&(ip[:,1]>=y)&(ip[:,1]<Y)).sum()) for x,y,X,Y in ANCHORS]
    if min(counts)<2 or np.ptp(ip[:,0])<250 or np.ptp(ip[:,1])<35:return fail('ANCHOR_COVERAGE_INSUFFICIENT')
    def project(a):return cv2.perspectiveTransform(a.reshape(1,-1,2),H)[0]
    err=np.linalg.norm(project(ip)-iq,axis=1)
    if not np.isfinite(err).all() or np.quantile(err,.9)>3.2:return fail('REPROJECTION_ERROR')
    den=PANEL@H[2,:2]+H[2,2]
    if min(abs(den))<1e-6 or not (np.all(den>0) or np.all(den<0)):return fail('PROJECTIVE_POLE')
    quad,digits=project(PANEL),project(DIGITS)
    if not np.isfinite(quad).all() or not np.isfinite(digits).all():return fail('GEOMETRY_INVALID')
    if not cv2.isContourConvex(quad) or cv2.contourArea(quad,oriented=True)<=0:return fail('GEOMETRY_INVALID')
    for pts in (quad,digits):
        if not ((pts[:,0]>=2)&(pts[:,0]<1022)&(pts[:,1]>=2)&(pts[:,1]<598)).all():return fail('OUT_OF_FRAME')
    area=cv2.contourArea(quad)/cv2.contourArea(PANEL)
    expected=1024*600/(640*360)
    if not .5<=area/expected<=2:return fail('SCALE_OUT_OF_RANGE')
    if min(np.linalg.norm(digits[(i+1)%4]-digits[i]) for i in range(4))<8:return fail('DIGIT_TOO_SMALL')
    rect=cv2.warpPerspective(frame,H,REFERENCE_SIZE,flags=cv2.INTER_LINEAR|cv2.WARP_INVERSE_MAP)
    scores=[_corr(reference[y:Y,x:X],rect[y:Y,x:X]) for x,y,X,Y in ANCHORS]
    out.update(anchor_scores=[round(s,3) for s in scores],reprojection_p90=round(float(np.quantile(err,.9)),3))
    if min(scores)<.72 or np.mean(scores)<.83:return fail('ANCHOR_CORRELATION_FAILED')
    return dict(out,status='SHADOW_GEOMETRY_LOCALIZED',reason='CANDIDATE_ONLY',digit_quad=digits.round(2).tolist())
