/** Offline, Apps Script V8-compatible monitoring policy. No network calls or triggers.
 * Acquisition/recognition adapters must supply a verified frame timestamp and reading.
 * All time inputs are Unix milliseconds. Persist returned state before the next attempt.
 */
function freezerPolicyConfig(threshold) {
  if (!Number.isInteger(threshold) || threshold < 0 || threshold > 99) throw new Error('INVALID_THRESHOLD');
  return {threshold, intervalMs:300000, maxAgeMs:180000, missingMs:900000, maxBackoffMs:3600000};
}
function freezerInitialState(now) {
  return {startedMs:now, nextAttemptMs:now, lastFrameMs:null, lastGoodMs:null,
    failures:0, missingNotified:false, lowNotified:false};
}
function freezerMayAttempt(s, now) { return Number.isFinite(now) && now >= s.nextAttemptMs; }
function freezerHealth(s, now, cfg) {
  const elapsed=now-(s.lastGoodMs==null?s.startedMs:s.lastGoodMs);
  const events=[];
  if(elapsed>=cfg.missingMs&&!s.missingNotified){s={...s,missingNotified:true};events.push({type:'MONITORING_LOSS'});}
  return {state:s,events};
}
function freezerApplyResult(state, result, now, cfg) {
  // An overlapping or early invocation must not consume an extra camera request.
  if(!freezerMayAttempt(state,now)) return {...freezerHealth(state,now,cfg),row:null,attempted:false};
  let s={...state,nextAttemptMs:now+cfg.intervalMs};
  let reason=result&&result.reason||'NO_RESULT';
  let valid=result&&result.ok===true&&Number.isInteger(result.reading)&&result.reading>=0&&result.reading<=99;
  if(valid){const f=freezerFreshness(result.frameMs,now,s.lastFrameMs,cfg.maxAgeMs);valid=f.ok;reason=f.reason||'';}
  if(!valid){
    s.failures+=1;
    const status=result&&result.httpStatus;
    if(status===429 || status===503){
      const retry=result&&Number.isFinite(result.retryAfterMs)?Math.max(0,result.retryAfterMs):0;
      // Never shorten a server-specified delay. Local fallback is capped.
      s.nextAttemptMs=now+Math.max(cfg.intervalMs,retry,Math.min(cfg.maxBackoffMs,cfg.intervalMs*2**Math.min(s.failures,12)));
    }
    return {...freezerHealth(s,now,cfg),row:null,attempted:true,reason};
  }
  const events=[];
  if(s.missingNotified) events.push({type:'MONITORING_RESTORED'});
  s.missingNotified=false;s.failures=0;s.lastGoodMs=now;s.lastFrameMs=result.frameMs;
  if(result.reading<cfg.threshold){if(!s.lowNotified)events.push({type:'BELOW_THRESHOLD',reading:result.reading,threshold:cfg.threshold});s.lowNotified=true;}
  else {if(s.lowNotified)events.push({type:'THRESHOLD_RECOVERED',reading:result.reading});s.lowNotified=false;}
  return {state:s,events,row:{frameMs:result.frameMs,receivedMs:now,reading:result.reading},attempted:true};
}
