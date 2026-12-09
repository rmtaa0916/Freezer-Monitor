"""Opt-in private shadow protocol, all fresh distinct frames, never accepted readings."""
import hashlib,struct
MAX_FRAME=1000000
def pack(frames):
    if not isinstance(frames,(list,tuple)) or not 1<=len(frames)<=3:raise ValueError('FRAME_COUNT')
    if any(not isinstance(f,bytes) or not 4<=len(f)<=MAX_FRAME or f[:2]!=b'\xff\xd8' or f[-2:]!=b'\xff\xd9' for f in frames):raise ValueError('FRAME_INVALID')
    if len({hashlib.sha256(f).digest() for f in frames})!=len(frames):raise ValueError('DUPLICATE_FRAME')
    return bytes([len(frames)])+b''.join(struct.pack('>I',len(f))+f for f in frames)
def unpack(raw):
    if not raw or not 1<=raw[0]<=3:raise ValueError('FRAME_COUNT')
    pos=1;frames=[]
    for _ in range(raw[0]):
        if pos+4>len(raw):raise ValueError('TRUNCATED')
        n=struct.unpack('>I',raw[pos:pos+4])[0];pos+=4
        if not 4<=n<=MAX_FRAME or pos+n>len(raw):raise ValueError('FRAME_SIZE')
        frames.append(raw[pos:pos+n]);pos+=n
    if pos!=len(raw):raise ValueError('TRAILING_DATA')
    pack(frames)
    return frames
def safe_sequence(results):
    from adaptive_digit_shadow import consensus
    out={'sequence_status':'DIGIT_SEQUENCE_UNCERTAIN','localized_frames':0,'candidate_frames':0}
    observations=[]
    for i,r in enumerate(results):
        located=r.get('status')=='SHADOW_PANEL_LOCALIZED'
        q=r.get('digit_shadow',{})
        out['localized_frames']+=int(located)
        out['candidate_frames']+=int(located and q.get('status')=='DIGIT_SHADOW_CANDIDATE')
        observations.append({'fingerprint':str(i),'fresh':True,'localized':located,'result':q})
    # Transport already rejects duplicate raw JPEGs. Freshness is established by caller.
    c=consensus(observations)
    out['sequence_status']=c['status']
    return out # NO candidate value, even on agreement

def selected_handoff(results,frames,selected):
    """Candidate is bound to the exact fresh selected JPEG, never a validated reading."""
    from adaptive_digit_shadow import consensus
    out=dict(status='ADAPTIVE_HANDOFF_UNCERTAIN',validated=False,reading=None,candidate=None)
    if not 2<=len(results)==len(frames)<=3 or type(selected) is not int or not 0<=selected<len(frames):
        return out
    try:pack(frames)
    except ValueError:return out
    obs=[dict(fingerprint=hashlib.sha256(f).hexdigest(),fresh=True,
              localized=r.get('status')=='SHADOW_PANEL_LOCALIZED',result=r.get('digit_shadow',{}))
         for f,r in zip(frames,results)]
    c=consensus(obs)
    q=obs[selected]['result']
    if c.get('status')!='DIGIT_SEQUENCE_SHADOW_CANDIDATE' or q.get('status')!='DIGIT_SHADOW_CANDIDATE':
        return out
    n=c.get('candidate')
    if type(n) is not int or not -99<=n<=0 or q.get('candidate')!=n:return out
    return dict(out,status='ADAPTIVE_HANDOFF_CANDIDATE',candidate=n,
                fingerprint=obs[selected]['fingerprint'][:16])
