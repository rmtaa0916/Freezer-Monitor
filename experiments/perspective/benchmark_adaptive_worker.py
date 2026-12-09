import hashlib,json,os,statistics,subprocess,sys,tempfile,time
from pathlib import Path
import cv2,numpy as np
cv2.setNumThreads(1)
root=Path(__file__).resolve().parents[2]
rng=np.random.default_rng(99)
a=np.full((360,640),70,np.uint8)
a[91:215,145:503]=cv2.GaussianBlur(rng.integers(20,240,(124,358),dtype=np.uint8),(3,3),.6)
f=cv2.warpAffine(a,np.float32([[1,0,83],[0,1,42]]),(640,360),borderValue=70)
ok,jpg=cv2.imencode('.jpg',f,[cv2.IMWRITE_JPEG_QUALITY,95]);assert ok
times=[]
with tempfile.TemporaryDirectory() as d:
    entries=[]
    for i,arr in enumerate((a,np.clip(a.astype(np.int16)+5,0,255).astype(np.uint8))):
        p=Path(d)/str(i);b=arr.tobytes();p.write_bytes(b);p.chmod(0o600)
        entries.append({'path':str(p),'sha256':hashlib.sha256(b).hexdigest()})
    data=json.dumps(entries).encode()+b'\n'+jpg.tobytes()
    for i in range(6):
        t=time.monotonic()
        r=subprocess.run([sys.executable,str(root/'cloud/adaptive_worker.py')],input=data,capture_output=True,timeout=2.5,check=True,env={'PATH':os.defpath,'OPENBLAS_NUM_THREADS':'1','OMP_NUM_THREADS':'1','MKL_NUM_THREADS':'1'})
        q=json.loads(r.stdout);assert q['status']=='SHADOW_PANEL_LOCALIZED' and q['matched_profiles']==2,q
        times.append((time.monotonic()-t)*1000)
print('SYSTEM_WORKER_BENCHMARK n=6 profiles=2 median_ms=%.1f max_ms=%.1f'%(statistics.median(times),max(times)))
