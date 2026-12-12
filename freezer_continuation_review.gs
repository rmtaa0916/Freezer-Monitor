// Non-authorizing stop receipt and next-cycle readiness assessment.
// A stopped trial is never reactivated by these functions.
function freezerTrialStopEvidence_(cfg,reason,now,phase){
  var valid=cfg&&cfg.active===true&&Number.isSafeInteger(cfg.started)&&Number.isSafeInteger(cfg.ends)&&cfg.ends-cfg.started===259200000;
  return {v:1,phase:phase,reason:['TIME_LIMIT','ROW_LIMIT','OPERATOR_STOP'].indexOf(reason)>=0?reason:'UNKNOWN',
    trialStarted:valid?cfg.started:null,trialEnds:valid?cfg.ends:null,
    observedAt:now,completedAt:null,activationAuthorized:false};
}
function freezerContinuationReview_(s,now){
  var result=function(status,reason){return {status:status,reason:reason,activationAuthorized:false,automaticRestartEnabled:false};};
  if(!s||!Number.isSafeInteger(now)||now<0)return result('BLOCKED','INPUT_INVALID');
  var e=s.stopEvidence,p=s.preflight;
  if(!e||e.v!==1||e.phase!=='STOPPED'||e.reason!=='TIME_LIMIT'||
    !Number.isSafeInteger(e.trialStarted)||!Number.isSafeInteger(e.trialEnds)||e.trialEnds-e.trialStarted!==259200000||
    !Number.isSafeInteger(e.observedAt)||!Number.isSafeInteger(e.completedAt)||
    e.observedAt<e.trialEnds||e.completedAt<e.observedAt||now<e.completedAt||
    now-e.trialEnds>600000||e.trialStarted!==s.expectedTrialStarted)
    return result('BLOCKED','STOP_EVIDENCE_REVIEW_REQUIRED');
  if(!p||p.status!=='PREFLIGHT_COMPLETE'||p.trialState!=='INACTIVE'||p.leaseState!=='NONE'||
    p.ownedTriggerCount!==0||p.renewalReview!==false||s.receiptsReconciled!==true)
    return result('BLOCKED','MONITOR_STATE_REVIEW_REQUIRED');
  var health=s.lastVerifiedHealthAt;
  if(!Number.isSafeInteger(health)||health>now||now-health>600000||s.sessionReady!==true)
    return result('BLOCKED','HEALTH_REVIEW_REQUIRED');
  if(!s.archive||s.archive.status!=='ARCHIVE_READBACK_VERIFIED'||s.archive.readbackVerified!==true||
    s.archive.sourceDigest!==s.archive.readbackDigest||s.archive.sourceDigest!==s.archive.currentSourceDigest||
    typeof s.archive.sourceDigest!=='string'||! /^[a-f0-9]{64}$/.test(s.archive.sourceDigest))
    return result('BLOCKED','ARCHIVE_REVIEW_REQUIRED');
  if(p.fullTrialCapacity!==true||p.lastRow!==1||p.availableRows<865)
    return result('BLOCKED','NEW_LOG_CAPACITY_REQUIRED');
  return result('OWNER_REVIEW_REQUIRED','BOUNDED_CONTINUATION_PLAN_READY');
}
