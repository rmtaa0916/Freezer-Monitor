"""Bounded private profile loading and conservative agreement. No auto enrollment."""
import base64,hashlib,json,os,re,stat
from pathlib import Path
import numpy as np
MAX_PROFILES=2
SIZE=640*360
MAX_MANIFEST=96000
MAX_JPEG_B64=45000
def load_profiles(manifest):
    if not isinstance(manifest,str) or len(manifest)>MAX_MANIFEST:raise ValueError('MANIFEST_INVALID')
    entries=json.loads(manifest)
    if not isinstance(entries,list) or not 1<=len(entries)<=MAX_PROFILES:raise ValueError('PROFILE_COUNT_INVALID')
    result=[];seen=set()
    for e in entries:
        if not isinstance(e,dict) or set(e) not in ({'path','sha256'},{'jpeg_b64','sha256'}):raise ValueError('PROFILE_INVALID')
        digest=e['sha256']
        if not isinstance(digest,str) or not re.fullmatch('[0-9a-f]{64}',digest) or digest in seen:raise ValueError('PROFILE_INVALID')
        if 'jpeg_b64' in e:
            from capture_metadata import jpeg_metadata
            import cv2
            encoded=e['jpeg_b64']
            if not isinstance(encoded,str) or not 4<=len(encoded)<=MAX_JPEG_B64:raise ValueError('PROFILE_SIZE_INVALID')
            raw=base64.b64decode(encoded,validate=True)
            if hashlib.sha256(raw).hexdigest()!=digest:raise ValueError('PROFILE_HASH_MISMATCH')
            m=jpeg_metadata(raw)
            if m.get('status')!='JPEG_DIMENSIONS_OBSERVED' or (m.get('width'),m.get('height'))!=(640,360):raise ValueError('PROFILE_DIMENSIONS_INVALID')
            a=cv2.imdecode(np.frombuffer(raw,np.uint8),cv2.IMREAD_GRAYSCALE)
            if a is None or a.shape!=(360,640):raise ValueError('PROFILE_DECODE_FAILED')
            seen.add(digest);result.append(a);continue
        p=Path(e['path'])
        if not p.is_absolute() or not re.fullmatch('[0-9a-f]{64}',digest) or digest in seen:raise ValueError('PROFILE_INVALID')
        # O_NOFOLLOW + fstat prevents symlink substitution and blocks nonregular files.
        fd=os.open(p,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK)
        with os.fdopen(fd,'rb') as f:
            st=os.fstat(f.fileno())
            if not stat.S_ISREG(st.st_mode) or st.st_mode&0o077 or st.st_size!=SIZE:raise ValueError('PROFILE_FILE_INVALID')
            b=f.read(SIZE+1)
        if len(b)!=SIZE or hashlib.sha256(b).hexdigest()!=digest:raise ValueError('PROFILE_HASH_MISMATCH')
        seen.add(digest);result.append(np.frombuffer(b,dtype=np.uint8).reshape(360,640))
    return result
def reconcile(results):
    out={'status':'PANEL_UNCERTAIN','reason':'NO_PROFILE_MATCH','shadow_only':True,'reading':None,'validated':False}
    good=[]
    for r in results:
        if r.get('status')!='SHADOW_PANEL_LOCALIZED':continue
        q=np.asarray(r.get('digit_quad'),dtype=float)
        if q.shape!=(4,2) or not np.isfinite(q).all():return dict(out,reason='PROFILE_GEOMETRY_INVALID')
        good.append((r,q))
    if not good:return out
    if any(np.max(np.linalg.norm(a-b,axis=1))>4 for _,a in good for _,b in good):
        return dict(out,reason='PROFILE_CONFLICT',matched_profiles=len(good))
    best=max((r for r,_ in good),key=lambda r:r['score'])
    # Geometry agreement cannot resolve contradictory digit evidence. Keep the
    # localization diagnostic, but prevent score selection from hiding a vote.
    candidates=[];conflict=False
    for r,_ in good:
        digit=r.get('digit_shadow',{})
        if digit.get('conflict') is True or digit.get('reason') in ('CROP_CONFLICT','PROFILE_DIGIT_CONFLICT'):
            conflict=True
        if digit.get('status')=='DIGIT_SHADOW_CANDIDATE':
            n=digit.get('candidate')
            if type(n) is not int or not -99<=n<=0:
                candidates.append(None)
            else:
                candidates.append(n)
    if conflict or None in candidates or len(set(candidates))>1:
        best=dict(best,digit_shadow=dict(status='DIGIT_SHADOW_UNCERTAIN',
                  reason='PROFILE_DIGIT_CONFLICT',shadow_only=True,
                  validated=False,reading=None,candidate=None))
    return dict(best,matched_profiles=len(good),shadow_only=True,reading=None,validated=False)
