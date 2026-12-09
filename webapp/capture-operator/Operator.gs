/** Experimental private operator module. Never install in an anonymous web app.
 * The original scheduler retains sole ownership of capture, lease and backoff.
 */
function freezerAuthorizeCaptureOperator_(){
  var p=PropertiesService.getScriptProperties();
  var owner=(p.getProperty('FREEZER_CAPTURE_OPERATOR_EMAIL')||'').trim().toLowerCase();
  var active=(Session.getActiveUser().getEmail()||'').trim().toLowerCase();
  var effective=(Session.getEffectiveUser().getEmail()||'').trim().toLowerCase();
  if(p.getProperty('FREEZER_CAPTURE_OPERATOR_ENABLED')!=='1'||!owner||active!==owner||effective!==owner)
    throw Error('CAPTURE_OPERATOR_ACCESS_DENIED');
  return p;
}
function freezerCaptureOperatorPage_(){
  freezerAuthorizeCaptureOperator_();
  return HtmlService.createHtmlOutputFromFile('CaptureOperator').setTitle('Coldwatch | Private capture controls');
}
function freezerCaptureOperatorStatus(){
  var p=freezerAuthorizeCaptureOperator_();
  var cfg=freezerReadTrialControl_(p),now=Date.now();
  if(!cfg||!cfg.active||now>=cfg.ends)return {status:'INACTIVE',retryAfterSeconds:null};
  if(p.getProperty('FREEZER_RENEWAL_INTENT_V1'))return {status:'RENEWAL_REVIEW_REQUIRED',retryAfterSeconds:null};
  if(cfg.lease&&cfg.lease.until>now)return {status:'BUSY',retryAfterSeconds:null};
  var backoff=freezerReadCaptureBackoff_(p);
  var next=Math.max(cfg.nextAllowed,backoff.nextMs);
  if(next>now)return {status:'COOLDOWN',retryAfterSeconds:Math.ceil((next-now)/1000)};
  return {status:'READY',retryAfterSeconds:0};
}
function freezerCaptureNow(){
  var p=freezerAuthorizeCaptureOperator_();
  var before=freezerCaptureOperatorStatus();
  if(before.status!=='READY')return before;
  // Recheck is performed by the existing scheduler under its own lease/lock.
  // A manual run may consume the next eligible monitoring slot. No forced run.
  var result;
  try{result=freezerScheduledTrialTick();}
  catch(e){return {status:'OUTCOME_UNCERTAIN',retryAfterSeconds:null};}
  var safe=['EARLY','BUSY','LOCK_BUSY','CAPTURE_COOLDOWN','INACTIVE','EXPIRED','ROW_LIMIT','RENEWAL_REVIEW_REQUIRED','RENEWAL_APPROVAL_REQUIRED','TRIAL_EXECUTION_ERROR','AVAILABLE_ADVISORY','RECOVERING','TEMPORARILY_UNAVAILABLE','PERSISTENT_UNAVAILABLE','INTEGRATED_CHECK_COMPLETE'];
  var status=typeof result==='string'&&safe.indexOf(result)>=0?result:'CHECK_MONITORING_LOG';
  return {status:status,retryAfterSeconds:null};
}
