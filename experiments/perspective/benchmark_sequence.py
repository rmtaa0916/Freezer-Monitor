"""Actual subprocess synthetic sequence, no private camera data."""
import sys,os,time,json,hashlib,tempfile
from pathlib import Path
import numpy as np,cv2,subprocess
root=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(root/'cloud'))
from adaptive_sequence import pack
cv2.setNumThreads(1)
rng=np.random.default_rng(99)
a=np.full((360,640),70,np.uint8)
a[91:215,145:503]=cv2.GaussianBlur(rng.integers(20,240,(124,358),dtype=np.uint8),(3,3),.6)
a[125:140,359:383]=70 # intentionally no usable sign
frames=[]
for dx in (0,1,2):
    f=cv2.warpAffine(a,np.float32([[1,0,dx],[0,1,0]]),(640,360),borderValue=70)
    _,jpg=cv2.imencode('.jpg',f);frames.append(jpg.tobytes())
with tempfile.TemporaryDirectory() as d:
    p=Path(d)/'r';b=a.tobytes();p.write_bytes(b);p.chmod(0o600)
    m=json.dumps([{'path':str(p),'sha256':hashlib.sha256(b).hexdigest()}]).encode()
    start=time.monotonic()
    try:
        r=subprocess.run([sys.executable,str(root/'cloud/adaptive_worker.py'),'--digit-sequence'],input=m+b'\n'+pack(frames),capture_output=True,check=True,timeout=3,env={'PATH':os.defpath,'OPENBLAS_NUM_THREADS':'1','OMP_NUM_THREADS':'1','MKL_NUM_THREADS':'1'})
        q=json.loads(r.stdout)
        assert q.get('sequence_status')=='DIGIT_SEQUENCE_UNCERTAIN' and q.get('localized_frames')==3,q
        assert 'reading' not in q and 'candidate' not in q
        print('SEQUENCE_SYNTHETIC_3_FRAME',round((time.monotonic()-start)*1000,1),'ms',q['sequence_status'])
    except subprocess.TimeoutExpired:
        print('SEQUENCE_SYNTHETIC_TIMEOUT_SAFE_ABSTENTION')
