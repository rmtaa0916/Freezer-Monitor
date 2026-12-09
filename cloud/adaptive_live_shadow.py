"""Default-off diagnostic worker, no recognition or notification effect."""
import json,math,os,subprocess,sys,time
from pathlib import Path
TIMEOUT=2.5
WORKER=Path(__file__).with_name('adaptive_worker.py')
def observe(sample,diagnostics,config=None,runner=subprocess.run):
    config=os.environ if config is None else config
    manifest=config.get('FREEZER_ADAPTIVE_PROFILE_MANIFEST')
    if config.get('FREEZER_ADAPTIVE_SHADOW')!='1' or not manifest:return False
    if diagnostics.get('alignment',{}).get('status')!='ALIGNMENT_FAILED':return False
    if not isinstance(sample,bytes) or not 4<=len(sample)<=1000000 or sample[:2]!=b'\xff\xd8' or sample[-2:]!=b'\xff\xd9':return False
    start=time.monotonic()
    try:
        line=manifest.encode('utf8')
        if len(line)>4095 or b'\n' in line or b'\r' in line:return False
        # Explicit approved interpreter choice; no arbitrary executable from configuration.
        python='/usr/bin/python3' if config.get('FREEZER_ADAPTIVE_SYSTEM_PYTHON')=='1' else sys.executable
        res=runner([python,str(WORKER)],input=line+b'\n'+sample,capture_output=True,timeout=TIMEOUT,
                   check=False,env={'PATH':os.defpath,'OPENBLAS_NUM_THREADS':'1','OMP_NUM_THREADS':'1','MKL_NUM_THREADS':'1'})
        if res.returncode!=0 or len(res.stdout)>2048:raise ValueError('WORKER_FAILED')
        q=json.loads(res.stdout)
        status=q.get('status')
        if status not in ('SHADOW_PANEL_LOCALIZED','PANEL_UNCERTAIN'):raise ValueError('WORKER_STATUS')
        # Validate every field before logging; no worker text or temperature values.
        parts=['CAPTURE_ADAPTIVE_SHADOW','status='+status]
        for key in ('matched_profiles','score','inliers','reprojection_p90','displacement_px'):
            if key in q:
                n=q[key]
                if type(n) not in (int,float) or not math.isfinite(n) or not 0<=n<=2000:raise ValueError('WORKER_METRIC')
                parts.append(key+'='+str(round(n,4)))
        parts.append('elapsed_ms='+str(round((time.monotonic()-start)*1000,1)))
        print(' '.join(parts),flush=True)
        return True
    except Exception:
        print('CAPTURE_ADAPTIVE_SHADOW_UNAVAILABLE',flush=True)
        return True # bounded attempt; avoid stacking another expensive shadow search
