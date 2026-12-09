"""Diagnostic-only temporal agreement. Never merges digits or synthesizes an image."""
from datetime import datetime
def observe(evaluated):
    result=dict(status='SHADOW_REFRESH_UNCERTAIN',validated=False,shadow_only=True,reading=None)
    if not isinstance(evaluated,list) or not 1<=len(evaluated)<=3:return result
    good=[];brightness=[];times=[];seen=set()
    for frame,diag,fresh,qualified,candidate in evaluated:
        if frame in seen:continue
        seen.add(frame)
        if diag.get('alignment',{}).get('status')!='ALIGNMENT_OK' or fresh.get('status')!='CLOCK_AGE_CANDIDATE_OK':continue
        try:
            clock=datetime.fromisoformat(diag['clock_candidate'])
            if clock.tzinfo is None:continue
            stamp=clock.timestamp()
        except (ValueError,TypeError,KeyError,OverflowError):continue
        times.append(stamp)
        vals=[]
        for label in ('left','right'):
            q=diag.get(label,{})
            v=q.get('contrast')
            if type(v) not in (int,float) or not 0<=v<=255:break
            vals.append(v)
        if len(vals)==2:brightness.append(vals)
        q=diag.get('recognition',{})
        if qualified and q.get('status')=='ADVISORY_CANDIDATE' and q.get('validated') is False and type(candidate) is int and 0<=candidate<=99 and q.get('candidate')==candidate:
            good.append((stamp,candidate))
    result.update(eligible_frames=len(times),qualified_frames=len(good))
    if brightness:
        result['contrast_spread']=[max(v[i] for v in brightness)-min(v[i] for v in brightness) for i in (0,1)]
    if not times or max(times)-min(times)>4:return result
    values={x[1] for x in good}
    if len(values)>1:
        result['status']='SHADOW_REFRESH_CONFLICT'
    elif len(values)==1 and len({x[0] for x in good})>=2:
        result['status']='SHADOW_REFRESH_AGREEMENT'
    # A single readable pair may be valid under existing policy, but is not
    # evidence of temporal consensus. Never output a new reading.
    return result
def log_observation(evaluated):
    r=observe(evaluated)
    spread=r.get('contrast_spread')
    print('CAPTURE_REFRESH_PHASE status='+r['status']+
          ' eligible='+str(r.get('eligible_frames',0))+
          ' qualified='+str(r.get('qualified_frames',0))+
          ' left_contrast_spread='+str(spread[0] if spread else 'UNKNOWN')+
          ' right_contrast_spread='+str(spread[1] if spread else 'UNKNOWN'),flush=True)
