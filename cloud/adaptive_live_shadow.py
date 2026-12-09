"""Default-off diagnostic worker, no recognition or notification effect."""
import json,math,os,subprocess,sys,time,re,hashlib
from adaptive_profiles import MAX_MANIFEST
from pathlib import Path
TIMEOUT=3.0
WORKER=Path(__file__).with_name('adaptive_worker.py')
def observe(sample,diagnostics,config=None,runner=subprocess.run,*,sequence_frames=None,handoff=None):
    config=os.environ if config is None else config
    manifest=config.get('FREEZER_ADAPTIVE_PROFILE_MANIFEST')
    inline=config.get('FREEZER_ADAPTIVE_REFERENCE_JPEG_B64')
    digest=config.get('FREEZER_ADAPTIVE_REFERENCE_SHA256')
    if inline or digest:
        if manifest or not isinstance(inline,str) or not 4<=len(inline)<=45000 or not isinstance(digest,str) or not re.fullmatch('[0-9a-f]{64}',digest):
            return False
        manifest=json.dumps([{'jpeg_b64':inline,'sha256':digest}],separators=(',',':'))
    # Required UTC window for inline cloud reference; no indefinite activation.
    if inline:
        from sampling_window import sampling_mode
        cfg={'FREEZER_SAMPLING_EXPERIMENT':'staggered','FREEZER_SAMPLING_START_UTC':config.get('FREEZER_ADAPTIVE_START_UTC',''),'FREEZER_SAMPLING_END_UTC':config.get('FREEZER_ADAPTIVE_END_UTC','')}
        if sampling_mode(cfg,time.time())!='staggered':return False
    if config.get('FREEZER_ADAPTIVE_SHADOW')!='1' or not manifest:return False
    if diagnostics.get('alignment',{}).get('status')!='ALIGNMENT_FAILED':return False
    if not isinstance(sample,bytes) or not 4<=len(sample)<=1000000 or sample[:2]!=b'\xff\xd8' or sample[-2:]!=b'\xff\xd9':return False
    start=time.monotonic()
    try:
        line=manifest.encode('utf8')
        if len(line)>MAX_MANIFEST-1 or b'\n' in line or b'\r' in line:return False
        # Explicit approved interpreter choice; no arbitrary executable from configuration.
        python='/usr/bin/python3' if config.get('FREEZER_ADAPTIVE_SYSTEM_PYTHON')=='1' else sys.executable
        argv=[python,str(WORKER)]
        payload=sample
        sequence=config.get('FREEZER_ADAPTIVE_DIGIT_SHADOW')=='1'
        enabled=sequence and config.get('FREEZER_ADAPTIVE_HANDOFF')=='1' and isinstance(handoff,dict)
        if sequence:
            from adaptive_sequence import pack
            # No extra acquisitions or retries; all existing fresh frames or abstain.
            if not sequence_frames or sample not in sequence_frames:return False
            payload=pack(sequence_frames)
            if enabled:argv.extend(('--digit-handoff',str(sequence_frames.index(sample))))
            else:argv.append('--digit-sequence')
        res=runner(argv,input=line+b'\n'+payload,capture_output=True,timeout=TIMEOUT,
                   check=False,env={'PATH':os.defpath,'OPENBLAS_NUM_THREADS':'1','OMP_NUM_THREADS':'1','MKL_NUM_THREADS':'1'})
        if res.returncode!=0 or len(res.stdout)>2048:raise ValueError('WORKER_FAILED')
        q=json.loads(res.stdout)
        status=q.get('status')
        if status not in ('SHADOW_PANEL_LOCALIZED','PANEL_UNCERTAIN'):raise ValueError('WORKER_STATUS')
        # Validate every field before logging; no worker text or temperature values.
        parts=['CAPTURE_ADAPTIVE_SHADOW','status='+status]
        for key in ('matched_profiles','score','inliers','reprojection_p90','displacement_px','startup_ms','decode_ms','features_ms','matching_ms'):
            if key in q:
                n=q[key]
                if type(n) not in (int,float) or not math.isfinite(n) or not 0<=n<=(3000 if key.endswith('_ms') else 2000):raise ValueError('WORKER_METRIC')
                parts.append(key+'='+str(round(n,4)))
        if sequence:
            st=q.get('sequence_status')
            if st not in ('DIGIT_SEQUENCE_UNCERTAIN','DIGIT_SEQUENCE_SHADOW_CANDIDATE'):raise ValueError('SEQUENCE_STATUS')
            n=q.get('sequence_frames');l=q.get('localized_frames');c=q.get('candidate_frames')
            if any(type(x) is not int for x in (n,l,c)) or n!=len(sequence_frames) or not 0<=c<=l<=n<=3:raise ValueError('SEQUENCE_COUNTS')
            if st=='DIGIT_SEQUENCE_SHADOW_CANDIDATE' and (l!=n or c<2):raise ValueError('SEQUENCE_CONSENSUS')
            parts.extend(('sequence_status='+st,'frames='+str(n),'localized_frames='+str(l),'candidate_frames='+str(c)))
        if enabled:
            h=q.get('handoff')
            if not isinstance(h,dict) or h.get('validated') is not False or h.get('reading') is not None:
                raise ValueError('HANDOFF_INVALID')
            st=h.get('status');n=h.get('candidate');fp=hashlib.sha256(sample).hexdigest()[:16]
            if st=='ADAPTIVE_HANDOFF_CANDIDATE':
                if q.get('sequence_status')!='DIGIT_SEQUENCE_SHADOW_CANDIDATE' or q.get('localized_frames')!=len(sequence_frames) or q.get('candidate_frames',0)<2 or type(n) is not int or not -99<=n<=0 or h.get('fingerprint')!=fp:
                    raise ValueError('HANDOFF_INVALID')
                handoff.update(status=st,candidate=n,fingerprint=fp,validated=False,reading=None)
            elif st=='ADAPTIVE_HANDOFF_UNCERTAIN' and n is None:
                handoff.update(status=st,candidate=None,validated=False,reading=None)
            else:raise ValueError('HANDOFF_INVALID')
        parts.append('elapsed_ms='+str(round((time.monotonic()-start)*1000,1)))
        print(' '.join(parts),flush=True)
        return True
    except subprocess.TimeoutExpired as e:
        raw=e.stderr if isinstance(e.stderr,bytes) else b''
        stages=[v.decode('ascii').removeprefix('ADAPTIVE_STAGE_') for v in raw.splitlines() if v in (b'ADAPTIVE_STAGE_IMPORT',b'ADAPTIVE_STAGE_REFERENCE',b'ADAPTIVE_STAGE_FEATURES',b'ADAPTIVE_STAGE_MATCHING',b'ADAPTIVE_STAGE_DONE')]
        print('CAPTURE_ADAPTIVE_SHADOW_UNAVAILABLE reason=WORKER_TIMEOUT stage='+(stages[-1] if stages else 'UNKNOWN')+' elapsed_ms='+str(round((time.monotonic()-start)*1000,1)),flush=True)
        return True
    except Exception:
        print('CAPTURE_ADAPTIVE_SHADOW_UNAVAILABLE reason=WORKER_REJECTED',flush=True)
        return True # bounded attempt; avoid stacking another expensive shadow search
