"""Bounded private profile loading and conservative agreement. No auto enrollment."""
import hashlib,json,os,re,stat
from pathlib import Path
import numpy as np
MAX_PROFILES=2
SIZE=640*360
def load_profiles(manifest):
    if not isinstance(manifest,str) or len(manifest)>4096:raise ValueError('MANIFEST_INVALID')
    entries=json.loads(manifest)
    if not isinstance(entries,list) or not 1<=len(entries)<=MAX_PROFILES:raise ValueError('PROFILE_COUNT_INVALID')
    result=[];seen=set()
    for e in entries:
        if not isinstance(e,dict) or set(e)!={'path','sha256'}:raise ValueError('PROFILE_INVALID')
        p=Path(e['path']); digest=e['sha256']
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
    return dict(best,matched_profiles=len(good),shadow_only=True,reading=None,validated=False)
