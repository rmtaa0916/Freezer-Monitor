"""One bounded frame, private profile manifest, JSON diagnostics only."""
import sys,json,time
STARTED=time.monotonic()
def stage(name):
    print('ADAPTIVE_STAGE_'+name,file=sys.stderr,flush=True)
from capture_metadata import jpeg_metadata
def validate_frame_header(raw):
    m=jpeg_metadata(raw)
    if m.get('status')!='JPEG_DIMENSIONS_OBSERVED' or (m.get('width'),m.get('height'))!=(640,360):
        raise ValueError('FRAME_DIMENSIONS_REJECTED')
def main():
    stage('IMPORT')
    import cv2
    import numpy as np
    from adaptive_profiles import load_profiles,reconcile,MAX_MANIFEST
    from adaptive_panel import locate,frame_features
    cv2.setNumThreads(1)
    ready=time.monotonic()
    stage('REFERENCE')
    # Manifest travels on stdin, not argv, and never appears in diagnostic logs.
    line=sys.stdin.buffer.readline(MAX_MANIFEST+1)
    if not line.endswith(b'\n') or len(line)>MAX_MANIFEST:raise ValueError('MANIFEST_INVALID')
    refs=load_profiles(line.decode('utf8').strip())
    raw=sys.stdin.buffer.read(1000001)
    if not 4<=len(raw)<=1000000 or raw[:2]!=b'\xff\xd8' or raw[-2:]!=b'\xff\xd9':raise ValueError('FRAME_INVALID')
    validate_frame_header(raw)
    frame=cv2.imdecode(np.frombuffer(raw,np.uint8),cv2.IMREAD_GRAYSCALE)
    if frame is None or frame.shape!=(360,640):raise ValueError('FRAME_INVALID')
    decoded=time.monotonic()
    stage('FEATURES')
    features=frame_features(frame)
    featured=time.monotonic()
    stage('MATCHING')
    r=reconcile([locate(ref,frame,features) for ref in refs])
    # Allowlisted metadata; do not expose coordinates, templates, file paths or a reading.
    keys=('status','reason','matched_profiles','score','inliers','reprojection_p90','displacement_px')
    result={k:r[k] for k in keys if k in r}
    result.update(startup_ms=round((ready-STARTED)*1000,1),decode_ms=round((decoded-ready)*1000,1),features_ms=round((featured-decoded)*1000,1),matching_ms=round((time.monotonic()-featured)*1000,1))
    stage('DONE')
    print(json.dumps(result,allow_nan=False))
if __name__=='__main__':
    try:main()
    except Exception:
        print('{"status":"PANEL_UNCERTAIN","reason":"WORKER_REJECTED"}')
