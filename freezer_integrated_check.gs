// Manual advisory-only end-to-end experiment.
// Requires existing session store and panel-alignment enrollment.
// Advisory-only monitoring. Trial mode may write a dedicated tab and perform due-only renewal.
// Never publishes accepted temperatures. Optional email is explicitly advisory, not a production alarm.
function freezerRunIntegratedCheck() { return freezerIntegratedCheck_(false); }
function freezerRunTrialCheck() { return freezerIntegratedCheck_(true); }
function freezerIntegratedCheck_(writeTrial,trialRunId) {
  var lock=LockService.getScriptLock();
  if(!lock.tryLock(10000))throw Error('MONITOR_BUSY');
  try {
    var p=PropertiesService.getScriptProperties(),s=freezerVaultRead_();
    freezerRequireTrialAccess_(p,trialRunId);
    if(p.getProperty('FREEZER_RENEWAL_INTENT_V1'))throw Error('RENEWAL_REVIEW_REQUIRED');
    var backoff=freezerReadCaptureBackoff_(p);
    var trial=writeTrial?freezerTrialTab_(false):null;
    if(trial&&trial.getLastRow()>=1001)throw Error('TRIAL_LOG_LIMIT_REACHED');
    if(Date.now()<backoff.nextMs){
      console.log('CAPTURE_COOLDOWN remaining_seconds='+Math.ceil((backoff.nextMs-Date.now())/1000));
      if(trialRunId)freezerRecordTrialGap_(p,trial,'CAPTURE_COOLDOWN');
      return 'CAPTURE_COOLDOWN';
    }
    var outcome=function(d,reason) {
      var result=freezerRecordVisibility_(p,d,reason,Date.now());
      var captured=!!d&&d.status==='INTEGRATED_CHECK_COMPLETE';
      var next=freezerCaptureBackoffStep_(backoff,captured,Date.now());
      p.setProperty('FREEZER_CAPTURE_BACKOFF_V1',JSON.stringify(next));
      if(!captured)console.log('CAPTURE_BACKOFF failures='+next.failures+' retry_after_seconds='+Math.ceil((next.nextMs-Date.now())/1000));
      if(trial)freezerAppendTrial_(trial,d,result,p,trialRunId,reason);
      return result;
    };
    var token=p.getProperty('FREEZER_STAGING_API_TOKEN');
    var did=p.getProperty('FREEZER_EXPECTED_DEVICE_ID');
    var f09=p.getProperty('FREEZER_F09_ADVISORY_ENABLED')==='1';
    var ref=f09?p.getProperty('FREEZER_PANEL_ALIGNMENT_F09'):p.getProperty('FREEZER_PANEL_ALIGNMENT_V1');
    if(f09&&(!ref||ref.indexOf('F09:')!==0))throw Error('F09_REFERENCE_REQUIRED');
    if(p.getProperty('FREEZER_F10_ADVISORY_ENABLED')==='1'){
      if(!f09)throw Error('F10_FALLBACK_REQUIRED');
      ref=freezerF10Reference_(p,ref);
    }
    var previous=p.getProperty('FREEZER_ADVISORY_CLOCK_V1');
    if(!token||! /^[a-f0-9]{64}$/.test(token)||!did||! /^[0-9]{1,24}$/.test(did)||s.revision<1||!ref)
      throw Error('INTEGRATED_CONFIGURATION_REQUIRED');
    var wantsSnapshot=!!trialRunId&&p.getProperty('FREEZER_TRIAL_SNAPSHOT_ENABLED')!=='0'&&/^[A-Za-z0-9_-]{10,100}$/.test(p.getProperty('FREEZER_CALIBRATION_FILE_ID')||'');
    var rid=String(Date.now())+'-'+Utilities.getUuid().toLowerCase();
    var request={revision:s.revision,envelope:s.envelope,expected_device_id:did,
      alignment_reference:ref,previous_clock:previous||null};
    if(wantsSnapshot)request.include_snapshot=true;
    var endpoint='https://freezer-monitor-staging.onrender.com/v1/camera/';
    function transport(path,body,requestId){
      var headers={Authorization:'Bearer '+token};
      if(requestId)headers['X-Freezer-Request-Id']=requestId;
      var response=UrlFetchApp.fetch(endpoint+path,{
        method:'post',contentType:'application/json',headers:headers,
        payload:JSON.stringify(body),followRedirects:false,validateHttpsCertificates:true,muteHttpExceptions:true
      });
      var code=response.getResponseCode(),raw=response.getContentText(),parsed=null;
      if(raw.length<=(wantsSnapshot?1400000:16000)){try{parsed=JSON.parse(raw);}catch(e){}}
      return {code:code,data:parsed};
    }
    console.log('TRIAL_TRANSPORT_START id='+rid);
    var delivery=freezerTransportReceipt_(rid,
      function(){return transport('integrated-check',request,rid);},
      function(){return transport('integrated-receipt',{request_id:rid},null);},
      function(ms){Utilities.sleep(ms);},function(){return Date.now();},
      function(stage,detail){console.log('TRIAL_TRANSPORT_DIAGNOSTIC id='+rid+' stage='+stage+' detail='+detail);});
    if(!delivery.data){
      console.log('TRIAL_TRANSPORT_UNRESOLVED id='+rid+' reason='+delivery.reason);
      outcome(null,delivery.reason);return delivery.reason;
    }
    var d=delivery.data;
    if(delivery.recovered){
      d.transport_recovered=true;
      console.log('TRIAL_TRANSPORT_RECOVERED id='+rid);
    }else console.log('TRIAL_TRANSPORT_COMPLETE id='+rid);
    if(d.revision!==s.revision||d.monitoring_enabled!==false||d.fresh_frame_verified!==false||
       (!wantsSnapshot&&Object.prototype.hasOwnProperty.call(d,'image_b64')))throw Error('INTEGRATED_BAD_RESPONSE');
    var rr=d.capture_retry;
    if(rr&&[0,1,2,3].indexOf(rr.attempts)>=0&&['NOT_ATTEMPTED','FIRST_ATTEMPT_FAILED','FIRST_ATTEMPT_SUCCEEDED','RETRY_SUCCEEDED','RETRY_FAILED','RETRY_BUDGET_EXHAUSTED'].indexOf(rr.status)>=0)
      console.log('TRIAL_CAPTURE_RETRY status='+rr.status+' attempts='+rr.attempts);
    var ses=d.session;
    if(ses&&['SESSION_NOT_DUE','RENEWAL_DUE','SESSION_EXPIRED'].indexOf(ses.status)>=0&&
        ses.renewal_performed===false&&Number.isFinite(ses.expires_in_seconds)&&Number.isFinite(ses.renewal_due_in_seconds))
      {
        console.log('SESSION '+ses.status+' expires_in_seconds='+ses.expires_in_seconds+' renewal_due_in_seconds='+ses.renewal_due_in_seconds);
        freezerSaveRenewalDue_(p,s.revision,ses.renewal_due_in_seconds);
      }
    else console.log('SESSION_STATUS_UNAVAILABLE');
    if(d.status!=='INTEGRATED_CHECK_COMPLETE') {
      var allowed=['CAPTURE_BUSY','TARGET_IDENTITY_MISMATCH','TARGET_OFFLINE','STREAM_ACTION_REJECTED','NO_HLS_ADDRESS',
        'NO_UNIQUE_HLS_ADDRESS','FRAME_DECODE_FAILED','CAPTURE_FAILED','SESSION_EXPIRED','SESSION_STATUS_UNAVAILABLE'];
      console.log('INTEGRATED_CHECK_INCOMPLETE '+(allowed.indexOf(d.status)>=0?d.status:'UNSPECIFIED'));
      var reasons=['UPSTREAM_RATE_LIMIT','UPSTREAM_ACCESS_REJECTED','UPSTREAM_NOT_FOUND','UPSTREAM_UNAVAILABLE','UPSTREAM_TIMEOUT','UPSTREAM_CONNECTION_FAILED','PROTOCOL_BLOCKED','STREAM_FORMAT_INVALID','STREAM_PROBE_FAILED','FFMPEG_NONZERO_EXIT','DECODER_TIMEOUT','DECODER_START_FAILED','EMPTY_FRAME','JPEG_INVALID'];
      if(reasons.indexOf(d.decoder_reason)>=0)console.log('FRAME_DECODER_DIAGNOSTIC '+d.decoder_reason);
      outcome(d,'CAPTURE_UNAVAILABLE');
      return 'CAPTURE_UNAVAILABLE';
    }
    if(d.purpose!=='advisory_only')throw Error('INTEGRATED_BAD_RESPONSE');
    // Recheck both direct and recovered replies against the receiver's clock.
    freezerRecheckReceiptFreshness_(d,Date.now());
    var a=d.diagnostics||{},t=a.alignment||{},q=a.recognition||{},f=d.freshness||{};
    if(['ALIGNMENT_OK','ALIGNMENT_FAILED'].indexOf(t.status)>=0&&[t.dx,t.dy,t.scale,t.angle,t.score,t.margin].every(Number.isFinite))
      console.log(t.status+' dx='+t.dx+' dy='+t.dy+' scale='+t.scale+' angle='+t.angle+' score='+t.score+' margin='+t.margin);
    else console.log('ALIGNMENT_UNVERIFIED');
    var clock=typeof a.clock_candidate==='string'&&/^\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d\+08:00$/.test(a.clock_candidate)?a.clock_candidate:null;
    var clockStatuses=['CLOCK_AGE_CANDIDATE_OK','CLOCK_STALE','CLOCK_NOT_ADVANCING','CLOCK_IN_FUTURE','CLOCK_UNREADABLE_OR_INVALID'];
    console.log('CLOCK '+(clockStatuses.indexOf(f.status)>=0?f.status:'UNVERIFIED')+' timestamp='+(clock||'UNREADABLE')+
      ' age_seconds='+(Number.isFinite(f.age_seconds)?f.age_seconds:'UNKNOWN'));
    var visibility=outcome(d,null);
    if(t.status==='ALIGNMENT_OK'&&q.validated===false) {
      var format=function(x) {
        return x&&Number.isInteger(x.hypothesis)&&x.hypothesis>=0&&x.hypothesis<=9&&Number.isFinite(x.fit_error)&&Number.isFinite(x.margin)
          ? x.hypothesis+' fit='+x.fit_error+' margin='+x.margin:'UNREADABLE';
      };
      console.log('DIGITS left='+format(q.left)+' right='+format(q.right));
      if(visibility.usable&&q.status==='ADVISORY_CANDIDATE'&&Number.isInteger(q.candidate)&&q.candidate>=0&&q.candidate<=99)
        console.log('TEMPERATURE_ADVISORY_CANDIDATE '+q.candidate+' validated=false');
      else if(visibility.qualified) console.log('TEMPERATURE_RECOVERY_SAMPLE_ONLY');
      else console.log('TEMPERATURE_UNCERTAIN');
    } else console.log('TEMPERATURE_UNCERTAIN');
    // Track advancing OCR hypotheses solely for replay testing, not accepted observations.
    if(clock&&f.status==='CLOCK_AGE_CANDIDATE_OK'&&f.verified===false&&(!previous||Date.parse(clock)>Date.parse(previous)))
      p.setProperty('FREEZER_ADVISORY_CLOCK_V1',clock);
    // Publish only the same frame after telemetry, alerts and clock state are committed.
    // A snapshot failure must never reverse or repeat the completed capture.
    if(wantsSnapshot){
      try{freezerPublishTrialSnapshot_(p,d);}
      catch(e){
        var known=['SNAPSHOT_RESPONSE_INVALID','SNAPSHOT_JPEG_INVALID','SNAPSHOT_HASH_MISMATCH','SNAPSHOT_TARGET_REQUIRED','SNAPSHOT_TARGET_NOT_PRIVATE','SNAPSHOT_UPDATE_UNVERIFIED'];
        console.log('TRIAL_SNAPSHOT_NOT_PUBLISHED reason='+(known.indexOf(e.message)>=0?e.message:'SNAPSHOT_DRIVE_WRITE_FAILED'));
      }
    }else if(trialRunId)console.log('TRIAL_SNAPSHOT_SKIPPED reason=DISABLED_OR_TARGET_MISSING');
    console.log('INTEGRATED_CHECK_COMPLETE monitoring=DISABLED');
    return 'INTEGRATED_CHECK_COMPLETE';
  }finally{lock.releaseLock();}
}


// Visibility state is independent of the temperature threshold. Never infer
// that the door is open, never reuse an old reading, never reset the panel.
function freezerVisibilityStep_(state,sample,now) {
  if(!Number.isFinite(now)||now<0)throw Error('VISIBILITY_BAD_TIME');
  var s=state?Object.assign({},state):{v:1,phase:'RECOVERING',lossSince:null,streak:0,lastClockMs:null,lastFingerprint:null};
  if(s.v!==1||['RECOVERING','AVAILABLE_ADVISORY','TEMPORARILY_UNAVAILABLE','PERSISTENT_UNAVAILABLE'].indexOf(s.phase)<0||
    !Number.isInteger(s.streak)||s.streak<0||s.streak>2||
    (s.lossSince!==null&&(!Number.isFinite(s.lossSince)||s.lossSince>now))||
    (s.lastClockMs!==null&&!Number.isFinite(s.lastClockMs)))throw Error('VISIBILITY_STATE_INVALID');
  var good=sample&&sample.qualified===true&&Number.isFinite(sample.clockMs)&&
    (s.lastClockMs===null||sample.clockMs>s.lastClockMs)&&typeof sample.fingerprint==='string'&&
    /^[a-f0-9]{16}$/.test(sample.fingerprint)&&sample.fingerprint!==s.lastFingerprint;
  if(!good){
    if(s.lossSince===null)s.lossSince=now;
    s.streak=0;
    s.phase=now-s.lossSince>=900000?'PERSISTENT_UNAVAILABLE':'TEMPORARILY_UNAVAILABLE';
    return {state:s,qualified:false,usable:false,lossSeconds:Math.floor((now-s.lossSince)/1000)};
  }
  s.lastClockMs=sample.clockMs;s.lastFingerprint=sample.fingerprint;
  // A single fresh, unique, qualified observation restores advisory visibility.
  // Preserve the existing state schema and capped streak for compatibility.
  s.streak=Math.min(2,s.streak+1);
  s.phase='AVAILABLE_ADVISORY';
  s.lossSince=null;
  return {state:s,qualified:true,usable:s.phase==='AVAILABLE_ADVISORY',
    lossSeconds:s.lossSince===null?0:Math.floor((now-s.lossSince)/1000)};
}

function freezerRecordVisibility_(p,d,reason,now) {
  var a=d&&d.diagnostics||{},t=a.alignment||{},q=a.recognition||{},f=d&&d.freshness||{};
  var clock=typeof a.clock_candidate==='string'&&/^\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d\+08:00$/.test(a.clock_candidate)?Date.parse(a.clock_candidate):NaN;
  var qualified=!!d&&d.status==='INTEGRATED_CHECK_COMPLETE'&&t.status==='ALIGNMENT_OK'&&
    f.status==='CLOCK_AGE_CANDIDATE_OK'&&q.status==='ADVISORY_CANDIDATE'&&q.validated===false&&
    Number.isInteger(q.candidate)&&q.candidate>=0&&q.candidate<=99&&Number.isFinite(clock);
  var old=p.getProperty('FREEZER_VISIBILITY_STATE_V1');
  var result=freezerVisibilityStep_(old?JSON.parse(old):null,{qualified:qualified,clockMs:clock,
    fingerprint:d&&d.fingerprint},now);
  p.setProperty('FREEZER_VISIBILITY_STATE_V1',JSON.stringify(result.state));
  var why=reason||(qualified?'QUALIFIED_SAMPLE':t.status!=='ALIGNMENT_OK'?'PANEL_NOT_CONFIRMED':
    f.status!=='CLOCK_AGE_CANDIDATE_OK'?'CLOCK_NOT_CONFIRMED':'DIGITS_NOT_CONFIRMED');
  console.log('VISIBILITY '+result.state.phase+' streak='+result.state.streak+
    ' unavailable_seconds='+result.lossSeconds+' reason='+why+' alert=DISABLED');
  return result;
}

// One bounded diagnostic tab, explicitly initialized by the operator.
function freezerTrialHeaders_() {
  return ['Received UTC','Camera timestamp candidate','Frame age seconds','Fingerprint','Capture status',
    'Alignment status','Alignment score','Clock status','Digit status','Visibility state',
    'Advisory magnitude (NOT VALIDATED)','Session revision','Manual reference magnitude','Reviewer notes',
    'Raw digit candidate (NOT VALIDATED)','Trial alert simulation','Diagnostic reason'];
}
function freezerTrialTab_(initialize) {
  var id=PropertiesService.getScriptProperties().getProperty('FREEZER_TRIAL_SPREADSHEET_ID');
  if(!id||! /^[A-Za-z0-9_-]{10,100}$/.test(id))throw Error('TRIAL_SPREADSHEET_ID_REQUIRED');
  var file=DriveApp.getFileById(id);
  if(file.isTrashed()||file.getSharingAccess()!==DriveApp.Access.PRIVATE||file.getEditors().length||file.getViewers().length)
    throw Error('TRIAL_SPREADSHEET_MUST_BE_PRIVATE');
  var ss=SpreadsheetApp.openById(id),name='Camera Trial - UNVALIDATED',tab=ss.getSheetByName(name),headers=freezerTrialHeaders_();
  if(!tab&&initialize){tab=ss.insertSheet(name);tab.getRange(1,1,1,headers.length).setValues([headers]);
    tab.setFrozenRows(1);tab.getRange(1,1,1,headers.length).setFontWeight('bold').setBackground('#e6eef5');
    tab.getRange('K:K').setNumberFormat('0');tab.getRange('M:M').setNumberFormat('0');}
  if(tab&&initialize&&tab.getLastColumn()===14&&
     JSON.stringify(tab.getRange(1,1,1,14).getValues()[0])===JSON.stringify(headers.slice(0,14))){
    tab.getRange(1,15,1,3).setValues([headers.slice(14)]);
    tab.getRange(1,15,1,3).setFontWeight('bold').setBackground('#e6eef5');
  }
  if(!tab||JSON.stringify(tab.getRange(1,1,1,headers.length).getValues()[0])!==JSON.stringify(headers))
    throw Error('TRIAL_TAB_NOT_INITIALIZED_OR_HEADER_MISMATCH');
  return tab;
}
function freezerInitializeTrialLog() {
  var lock=LockService.getScriptLock();
  if(!lock.tryLock(10000))throw Error('MONITOR_BUSY');
  try{freezerTrialTab_(true);console.log('TRIAL_LOG_READY monitoring=DISABLED');}finally{lock.releaseLock();}
}
function freezerAppendTrial_(tab,d,result,p,trialRunId,reason) {
  d=d||{};var a=d.diagnostics||{},t=a.alignment||{},q=a.recognition||{},f=d.freshness||{};
  var safe=function(v){return typeof v==='string'&&/^[A-Z_]{1,64}$/.test(v)?v:'UNAVAILABLE';};
  // Diagnostic codes may contain numeric HTTP statuses; keep other fields strict.
  var safeReason=function(v){return typeof v==='string'&&/^[A-Z][A-Z0-9_]{0,63}$/.test(v)?v:'UNAVAILABLE';};
  var clock=typeof a.clock_candidate==='string'&&/^\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d\+08:00$/.test(a.clock_candidate)?a.clock_candidate:'';
  var fp=typeof d.fingerprint==='string'&&/^[a-f0-9]{16}$/.test(d.fingerprint)?d.fingerprint:'';
  if(tab.getLastRow()>=1001)throw Error('TRIAL_LOG_LIMIT_REACHED');
  var cfg=trialRunId?freezerRequireTrialAccess_(p,trialRunId):null;
  var rawCandidate=result.qualified&&q.validated===false&&Number.isInteger(q.candidate)&&q.candidate>=0&&q.candidate<=99?q.candidate:'';
  var alert=null,now=Date.now();
  if(cfg){
    // The caller holds the script lock and has verified the active lease.
    // Read the current property just before making this observation's alert decision.
    cfg=freezerSyncTrialThreshold_(p,cfg);
    var old=p.getProperty('FREEZER_TRIAL_ALERT_V1'),state=old?JSON.parse(old):null,priorGood=null;
    // Reconcile stale health state with recent committed observations, before
    // appending the current row. Keep temperature excursion state independent.
    try{priorGood=freezerRecentTrialGood_(tab,cfg.started,now);}
    catch(e){console.log('TRIAL_HEALTH_HISTORY_READ_FAILED');}
    var reconciled=freezerReconcileTrialHealth_(state,priorGood,cfg.started,now);
    if(reconciled.changed)console.log('TRIAL_HEALTH_STATE_RECONCILED last_good_utc='+new Date(reconciled.state.lastGood).toISOString());
    alert=freezerTrialAlertStep_(reconciled.state,result.usable?rawCandidate:null,now,cfg.threshold,cfg.started);
  }
  tab.appendRow([new Date(now).toISOString(),clock,Number.isFinite(f.age_seconds)?f.age_seconds:'',fp,safe(d.status),
    safe(t.status),Number.isFinite(t.score)?t.score:'',safe(f.status),safe(q.status),result.state.phase,
    result.usable&&Number.isInteger(q.candidate)&&q.candidate>=0&&q.candidate<=99?q.candidate:'',
    Number.isInteger(d.revision)?d.revision:'','','',rawCandidate,
    alert?alert.events.join(' | '):'',safeReason(freezerTrialDiagnosticReason_(d,reason))]);
  if(alert){
    // Persist excursion state before any mail dispatch, so a crash never causes
    // an automatic duplicate. A recorded dispatch intent is not delivery proof.
    p.setProperty('FREEZER_TRIAL_ALERT_V1',JSON.stringify(alert.state));
    var events=alert.events.slice();
    if(cfg.email&&events.indexOf('WOULD_ALERT_AT_OR_BELOW_THRESHOLD')>=0){
      var delivery=freezerSendAdvisoryEmail_(p,cfg,rawCandidate,clock,fp,d);
      events.push(delivery);
      tab.getRange(tab.getLastRow(),16).setValue(events.join(' | '));
    }
    if(cfg.email&&p.getProperty('FREEZER_TRIAL_HEALTH_EMAIL')==='1'){
      var healthKind=freezerTrialHealthKind_(events,result.usable&&Number.isInteger(rawCandidate));
      if(healthKind){
        events.push(freezerSendTrialHealthEmail_(p,cfg,healthKind,clock));
        tab.getRange(tab.getLastRow(),16).setValue(events.join(' | '));
      }
    }
    events.forEach(function(e){console.log('TRIAL_ALERT_EVENT '+e);});
  }
  console.log('TRIAL_ROW_APPENDED unvalidated=true');
}

function freezerTestVisibilityRecovery() {
  var t=1000000,s=null;
  var sample=function(k){return {qualified:true,clockMs:t+k,fingerprint:('000000000000000'+k).slice(-16)};};
  var step=function(x,ms){var r=freezerVisibilityStep_(s,x,ms);s=r.state;return r;};
  if(!step(sample(1),t).usable)throw Error('TEST_FIRST_SAMPLE');
  if(!step(sample(2),t+1000).usable)throw Error('TEST_NORMAL');
  if(step(null,t+2000).state.phase!=='TEMPORARILY_UNAVAILABLE')throw Error('TEST_OCCLUSION');
  if(step(null,t+62000).usable)throw Error('TEST_ONE_MINUTE_OCCLUSION');
  if(step(sample(3),t+63000).state.phase!=='AVAILABLE_ADVISORY')throw Error('TEST_REOPEN_FIRST');
  if(!step(sample(4),t+64000).usable)throw Error('TEST_REOPEN_SECOND');
  if(step(sample(4),t+65000).usable)throw Error('TEST_REPLAY');
  if(step(null,t+966000).state.phase!=='PERSISTENT_UNAVAILABLE')throw Error('TEST_PROLONGED_LOSS');
  if(!step(sample(5),t+967000).usable)throw Error('TEST_PROLONGED_RECOVERY_FIRST');
  if(!step(sample(6),t+968000).usable)throw Error('TEST_PROLONGED_RECOVERY_SECOND');
  if(step({qualified:false,clockMs:t+7,fingerprint:'0000000000000007'},t+969000).usable)throw Error('TEST_UNQUALIFIED');
  if(step({qualified:true,clockMs:t+6,fingerprint:'0000000000000008'},t+970000).usable)throw Error('TEST_NONADVANCING_CLOCK');
  if(step({qualified:true,clockMs:t+9,fingerprint:'0000000000000006'},t+971000).usable)throw Error('TEST_REPEATED_FINGERPRINT');
  if(!step(sample(10),t+972000).usable)throw Error('TEST_IMMEDIATE_RESTORATION');
  console.log('VISIBILITY_RECOVERY_SYNTHETIC_OK 14/14');
}


// Due-only renewal is server-gated. Journal the attempt before dispatch;
// an unknown outcome blocks retries across Apps Script and Render restarts.
function freezerCheckSessionRenewal() {return freezerSessionRenewal_(null);}
function freezerSessionRenewal_(trialRunId) {
  var l=LockService.getScriptLock();
  if(!l.tryLock(10000))throw Error('MONITOR_BUSY');
  try {
    var p=PropertiesService.getScriptProperties(),s=freezerVaultRead_();
    freezerRequireTrialAccess_(p,trialRunId);
    var token=p.getProperty('FREEZER_STAGING_API_TOKEN');
    if(!token||! /^[a-f0-9]{64}$/.test(token)||s.revision<1)throw Error('RENEWAL_CONFIGURATION_REQUIRED');
    if(p.getProperty('FREEZER_RENEWAL_INTENT_V1'))throw Error('RENEWAL_REVIEW_REQUIRED');
    var rid=Utilities.getUuid();
    p.setProperty('FREEZER_RENEWAL_INTENT_V1',JSON.stringify({request_id:rid,revision:s.revision,started:Date.now()}));
    var r;
    try{
      r=UrlFetchApp.fetch('https://freezer-monitor-staging.onrender.com/v1/session/renew-if-due',{
        method:'post',contentType:'application/json',headers:{Authorization:'Bearer '+token},
        payload:JSON.stringify({revision:s.revision,envelope:s.envelope,request_id:rid}),
        followRedirects:false,validateHttpsCertificates:true,muteHttpExceptions:true});
    }catch(e){throw Error('RENEWAL_OUTCOME_UNCERTAIN');}
    if(r.getResponseCode()!==200)throw Error('RENEWAL_OUTCOME_UNCERTAIN');
    var d,raw=r.getContentText();
    if(raw.length>10000)throw Error('RENEWAL_OUTCOME_UNCERTAIN');
    try{d=JSON.parse(raw);}catch(e){throw Error('RENEWAL_OUTCOME_UNCERTAIN');}
    if(d.request_id!==rid||d.monitoring_enabled!==false)throw Error('RENEWAL_OUTCOME_UNCERTAIN');
    if(d.status==='SESSION_RENEWED'&&d.renewal_performed===true&&d.revision===s.revision+1){
      // Keep the journal until the new envelope is confirmed stored.
      var next=freezerVaultNext_(s.envelope,s.revision,d.envelope);
      p.setProperty('FREEZER_SESSION_ENVELOPE_V1',next);
      if(p.getProperty('FREEZER_SESSION_ENVELOPE_V1')!==next)throw Error('RENEWAL_COMMIT_UNVERIFIED');
      freezerSaveRenewalDue_(p,d.revision,d.renewal_due_in_seconds);
      p.deleteProperty('FREEZER_RENEWAL_INTENT_V1');
      console.log('SESSION_RENEWED revision='+d.revision);
      return d.status;
    }
    if(d.revision===s.revision&&d.renewal_performed===false&&
       ['RENEWAL_NOT_DUE','RENEWAL_APPROVAL_REQUIRED'].indexOf(d.status)>=0){
      p.deleteProperty('FREEZER_RENEWAL_INTENT_V1');
      if(d.status==='RENEWAL_NOT_DUE')freezerSaveRenewalDue_(p,s.revision,d.renewal_due_in_seconds);
      console.log(d.status+(Number.isFinite(d.renewal_due_in_seconds)?' renewal_due_in_seconds='+d.renewal_due_in_seconds:''));
      return d.status;
    }
    throw Error('RENEWAL_REVIEW_REQUIRED');
  }finally{l.releaseLock();}
}

function freezerReadCaptureBackoff_(p) {
  var raw=p.getProperty('FREEZER_CAPTURE_BACKOFF_V1');
  if(!raw)return {failures:0,nextMs:0};
  var s=JSON.parse(raw);
  if(!Number.isInteger(s.failures)||s.failures<0||s.failures>10||!Number.isFinite(s.nextMs)||s.nextMs<0)
    throw Error('CAPTURE_BACKOFF_STATE_INVALID');
  return s;
}
function freezerCaptureBackoffStep_(s,success,now) {
  if(success)return {failures:0,nextMs:0};
  var n=Math.min(10,s.failures+1);
  return {failures:n,nextMs:now+Math.min(300000,60000*Math.pow(2,n-1))};
}
function freezerTestCaptureBackoff() {
  var s={failures:0,nextMs:0},now=1000000;
  [60000,120000,240000,300000,300000].forEach(function(delay){
    s=freezerCaptureBackoffStep_(s,false,now);
    if(s.nextMs!==now+delay)throw Error('BACKOFF_TEST_FAILED');
    now=s.nextMs;
  });
  s=freezerCaptureBackoffStep_(s,true,now);
  if(s.failures!==0||s.nextMs!==0)throw Error('BACKOFF_RESET_FAILED');
  console.log('CAPTURE_BACKOFF_SYNTHETIC_OK 6/6');
}


// Only previously committed, usable, fresh, fingerprinted observations count.
// A bounded tail covers the 15-minute window many times over at a 5-minute cadence.
function freezerLatestTrialGood_(rows,started,now){
  var latest=null;
  rows.forEach(function(r){
    var when=typeof r[0]==='string'?Date.parse(r[0]):r[0] instanceof Date?r[0].getTime():NaN;
    var clock=typeof r[1]==='string'&&/^\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d\+08:00$/.test(r[1])?Date.parse(r[1]):NaN;
    var magnitude=r[10];
    if(!Number.isFinite(when)||when<started||when>now||!Number.isFinite(clock)||
       clock>when+10000||when-clock>120000||
       typeof r[3]!=='string'||!/^[a-f0-9]{16}$/.test(r[3])||
       r[4]!=='INTEGRATED_CHECK_COMPLETE'||r[5]!=='ALIGNMENT_OK'||
       r[7]!=='CLOCK_AGE_CANDIDATE_OK'||r[8]!=='ADVISORY_CANDIDATE'||
       r[9]!=='AVAILABLE_ADVISORY'||!Number.isInteger(magnitude)||magnitude<0||magnitude>99)return;
    if(latest===null||when>latest)latest=when;
  });
  return latest;
}
function freezerRecentTrialGood_(tab,started,now){
  var last=tab.getLastRow(),count=Math.min(24,Math.max(0,last-1));
  return count?freezerLatestTrialGood_(tab.getRange(last-count+1,1,count,11).getValues(),started,now):null;
}
function freezerReconcileTrialHealth_(state,priorGood,started,now){
  var s=state?Object.assign({},state):{lastGood:started,loss:false,low:false,lowStreak:0};
  // Do not overwrite a newer committed state or change temperature-alert latches.
  if(Number.isFinite(priorGood)&&priorGood>=started&&priorGood<=now&&
      Number.isFinite(s.lastGood)&&priorGood>s.lastGood){
    s.lastGood=priorGood;
    // A later successful historical observation already ended this old loss.
    s.loss=false;
    return {state:s,changed:true};
  }
  return {state:s,changed:false};
}
function freezerTrialHealthKind_(events,good){
  // Defensive dispatch guard: never send a loss email for a usable observation.
  if(good)return events.indexOf('WOULD_REPORT_MONITORING_RESTORED')>=0?'restored':null;
  return events.indexOf('WOULD_ALERT_MONITORING_LOSS')>=0?'loss':null;
}
function freezerTrialAlertStep_(state, candidate, now, threshold, started) {
  if(!Number.isInteger(threshold)||threshold<0||threshold>99||!Number.isFinite(now)||!Number.isFinite(started)||now<started)
    throw Error('TRIAL_ALERT_CONFIG_INVALID');
  var s=state?Object.assign({},state):{lastGood:started,loss:false,low:false,lowStreak:0};
  if(!Number.isFinite(s.lastGood)||s.lastGood>now||typeof s.loss!=='boolean'||typeof s.low!=='boolean'||!Number.isInteger(s.lowStreak)||s.lowStreak<0||s.lowStreak>2)
    throw Error('TRIAL_ALERT_STATE_INVALID');
  var events=[],good=Number.isInteger(candidate)&&candidate>=0&&candidate<=99;
  // Only an unavailable current observation can start a loss incident.
  // A successful current observation must never generate loss and recovery together.
  if(!good){
    if(now-s.lastGood>=900000&&!s.loss){s.loss=true;events.push('WOULD_ALERT_MONITORING_LOSS');}
    s.lowStreak=0;
    return {state:s,events:events};
  }
  if(s.loss){events.push('WOULD_REPORT_MONITORING_RESTORED');s.loss=false;}
  s.lastGood=now;
  if(candidate<=threshold){
    s.lowStreak=Math.min(2,s.lowStreak+1);
    if(!s.low){s.low=true;events.push('WOULD_ALERT_AT_OR_BELOW_THRESHOLD');}
  }else{
    s.lowStreak=0;
    if(s.low){s.low=false;events.push('WOULD_REPORT_THRESHOLD_RECOVERED');}
  }
  return {state:s,events:events};
}
function freezerTrialTickDecision_(cfg, now) {
  if(!cfg||cfg.active!==true)return 'INACTIVE';
  if(now>=cfg.ends)return 'EXPIRED';
  if(cfg.lease&&now<cfg.lease.until)return 'BUSY';
  if(now<cfg.nextAllowed)return 'EARLY';
  return 'RUN';
}

// Finite advisory trial. All writes are limited to the explicitly selected
// private workbook's dedicated unvalidated tab; never send email or alarms.
function freezerReadTrialControl_(p) {
  var raw=p.getProperty('FREEZER_TRIAL_CONTROL_V1');
  if(!raw)return null;
  var x=JSON.parse(raw);
  if(x.v!==1||x.active!==true||!Number.isFinite(x.started)||!Number.isFinite(x.ends)||
    x.ends-x.started!==259200000||!Number.isFinite(x.nextAllowed)||
    !Number.isInteger(x.threshold)||x.threshold<0||x.threshold>99||
    (x.email!==undefined&&x.email!==null&&!freezerParseTrialRecipients_(x.email))||
    typeof x.spreadsheetId!=='string'||! /^[A-Za-z0-9_-]{10,100}$/.test(x.spreadsheetId)||
    (x.lease!==null&&(!x.lease||typeof x.lease.id!=='string'||!Number.isFinite(x.lease.until))))
    throw Error('TRIAL_CONTROL_INVALID');
  return x;
}
function freezerRequireTrialAccess_(p,id) {
  var x=freezerReadTrialControl_(p);
  if(!id){if(x)throw Error('TRIAL_ACTIVE_USE_STATUS_OR_STOP');return null;}
  if(!x||!x.lease||x.lease.id!==id||Date.now()>=x.lease.until||
    p.getProperty('FREEZER_TRIAL_SPREADSHEET_ID')!==x.spreadsheetId)throw Error('TRIAL_LEASE_REJECTED');
  return x;
}
function freezerSaveRenewalDue_(p,revision,seconds) {
  if(!Number.isInteger(revision)||revision<1||!Number.isFinite(seconds)||seconds<0||seconds>31536000)
    throw Error('RENEWAL_DUE_INVALID');
  p.setProperty('FREEZER_RENEWAL_DUE_V1',JSON.stringify({revision:revision,dueMs:Date.now()+seconds*1000}));
}
function freezerDeleteTrialTriggers_() {
  ScriptApp.getProjectTriggers().forEach(function(t){
    if(t.getHandlerFunction()==='freezerScheduledTrialTick')ScriptApp.deleteTrigger(t);
  });
}
function freezerStopTrialLocked_(p,reason) {
  p.deleteProperty('FREEZER_TRIAL_CONTROL_V1');
  freezerDeleteTrialTriggers_();
  console.log('TRIAL_STOPPED reason='+reason+' production_monitoring=DISABLED');
}
function freezerStartTrial() {
  var lock=LockService.getScriptLock();
  if(!lock.tryLock(10000))throw Error('MONITOR_BUSY');
  try{
    var p=PropertiesService.getScriptProperties(),s=freezerVaultRead_();
    if(freezerReadTrialControl_(p))throw Error('TRIAL_ALREADY_ACTIVE');
    if(p.getProperty('FREEZER_RENEWAL_INTENT_V1'))throw Error('RENEWAL_REVIEW_REQUIRED');
    var token=p.getProperty('FREEZER_STAGING_API_TOKEN'),did=p.getProperty('FREEZER_EXPECTED_DEVICE_ID');
    if(s.revision<1||!token||! /^[a-f0-9]{64}$/.test(token)||!did||! /^[0-9]{1,24}$/.test(did)||!p.getProperty('FREEZER_PANEL_ALIGNMENT_V1'))
      throw Error('INTEGRATED_CONFIGURATION_REQUIRED');
    var thresholdRaw=p.getProperty('FREEZER_TRIAL_THRESHOLD'),threshold=thresholdRaw===null?79:Number(thresholdRaw);
    if(thresholdRaw!==null&&! /^\d{1,2}$/.test(thresholdRaw)||!Number.isInteger(threshold)||threshold<0||threshold>99)
      throw Error('TRIAL_THRESHOLD_INVALID');
    var email=freezerTrialEmailConfig_(p);
    if(email&&MailApp.getRemainingDailyQuota()<freezerParseTrialRecipients_(email).length)throw Error('TRIAL_EMAIL_QUOTA_UNAVAILABLE');
    var tab=freezerTrialTab_(true);
    if(tab.getLastRow()>136)throw Error('TRIAL_LOG_INSUFFICIENT_CAPACITY');
    freezerDeleteTrialTriggers_();
    var now=Date.now(),cfg={v:1,active:true,started:now,ends:now+259200000,nextAllowed:now,
      threshold:threshold,email:email,spreadsheetId:p.getProperty('FREEZER_TRIAL_SPREADSHEET_ID'),lease:null};
    // Preserve the panel reference, token, replay history and existing backoff.
    p.deleteProperty('FREEZER_VISIBILITY_STATE_V1');
    p.deleteProperty('FREEZER_TRIAL_ALERT_V1');
    ScriptApp.newTrigger('freezerScheduledTrialTick').timeBased().everyMinutes(5).create();
    p.setProperty('FREEZER_TRIAL_CONTROL_V1',JSON.stringify(cfg));
    console.log('TRIAL_STARTED interval_minutes=5 duration_hours=72 inclusive_threshold='+threshold+' advisory_email='+(email?'ENABLED':'DISABLED')+' production_monitoring=DISABLED');
  }finally{lock.releaseLock();}
}
function freezerStopTrial() {
  var lock=LockService.getScriptLock();
  if(!lock.tryLock(10000))throw Error('MONITOR_BUSY');
  try{freezerStopTrialLocked_(PropertiesService.getScriptProperties(),'OPERATOR_STOP');}
  finally{lock.releaseLock();}
}
// Active trial remains usable if a property is missing or mistyped.
function freezerTrialThresholdProperty_(p,cfg){
  var raw=p.getProperty('FREEZER_TRIAL_THRESHOLD');
  if(raw===null)return {value:cfg.threshold,status:'MISSING_RETAINED'};
  if(typeof raw!=='string'||!/^\d{1,2}$/.test(raw))return {value:cfg.threshold,status:'INVALID_RETAINED'};
  var value=Number(raw);
  return {value:value,status:value===cfg.threshold?'SYNCED':'PENDING'};
}
// Called under the existing monitoring lock. Never change recipients, expiry,
// lease, schedule, or the independent monitoring-loss state.
function freezerSyncTrialThreshold_(p,cfg){
  var requested=freezerTrialThresholdProperty_(p,cfg);
  if(requested.status!=='PENDING'){
    if(requested.status!=='SYNCED')console.log('TRIAL_THRESHOLD_'+requested.status+' active='+cfg.threshold);
    return cfg;
  }
  var updated=Object.assign({},cfg,{threshold:requested.value}),updates={};
  var state=p.getProperty('FREEZER_TRIAL_ALERT_V1');
  if(state){
    var a=JSON.parse(state);
    a.low=false;a.lowStreak=0;
    updates.FREEZER_TRIAL_ALERT_V1=JSON.stringify(a);
  }
  updates.FREEZER_TRIAL_CONTROL_V1=JSON.stringify(updated);
  p.setProperties(updates,false);
  console.log('TRIAL_THRESHOLD_AUTO_UPDATED previous='+cfg.threshold+' threshold='+updated.threshold);
  return updated;
}
function freezerTrialStatus() {
  var p=PropertiesService.getScriptProperties(),cfg=freezerReadTrialControl_(p);
  if(!cfg){console.log('TRIAL_INACTIVE');return;}
  var requested=freezerTrialThresholdProperty_(p,cfg);
  console.log('TRIAL_ACTIVE ends_utc='+new Date(cfg.ends).toISOString()+' threshold='+cfg.threshold+
    ' requested_threshold='+requested.value+' threshold_sync='+requested.status+
    ' remaining_minutes='+Math.max(0,Math.ceil((cfg.ends-Date.now())/60000))+
    ' advisory_email='+(cfg.email?'ENABLED':'DISABLED')+' recipients='+(cfg.email?freezerParseTrialRecipients_(cfg.email).length:0)+' renewal_review_pending='+!!p.getProperty('FREEZER_RENEWAL_INTENT_V1')+' production_monitoring=DISABLED');
}
function freezerRecordTrialGap_(p,tab,reason) {
  var cfg=freezerReadTrialControl_(p);
  if(!cfg||!cfg.lease)throw Error('TRIAL_LEASE_REJECTED');
  freezerRequireTrialAccess_(p,cfg.lease.id);
  var result=freezerRecordVisibility_(p,null,reason,Date.now());
  freezerAppendTrial_(tab,null,result,p,cfg.lease.id,reason);
}
function freezerScheduledTrialTick() {
  var began=Date.now(),p=PropertiesService.getScriptProperties(),cfg=null,result='TICK_EXCEPTION';
  var id=Utilities.getUuid().slice(0,8);
  console.log('TRIAL_TICK_START id='+id+' utc='+new Date(began).toISOString());
  try{
    cfg=freezerReadTrialControl_(p);
    result=freezerScheduledTrialTickCore_()||'TICK_RETURN_UNSPECIFIED';
    return result;
  }finally{
    var finished=Date.now();
    console.log('TRIAL_TICK_END id='+id+' status='+result+' elapsed_ms='+(finished-began));
    if(cfg){
      var lock=LockService.getScriptLock();
      if(lock.tryLock(1000)){
        try{
          var raw=p.getProperty('FREEZER_TRIAL_RUNTIME_V1'),state=raw?JSON.parse(raw):null;
          var current=freezerReadTrialControl_(p);
          if(!current||current.started===cfg.started){
            var next=freezerRuntimeStep_(state,cfg.started,began,finished);
            p.setProperty('FREEZER_TRIAL_RUNTIME_V1',JSON.stringify(next));
            var journal=p.getProperty('FREEZER_TRIAL_TICK_AUDIT_V1');
            var audit=freezerTickAuditStep_(journal?JSON.parse(journal):null,cfg.started,began,finished,result);
            p.setProperty('FREEZER_TRIAL_TICK_AUDIT_V1',JSON.stringify(audit));
          }
        }catch(e){console.log('TRIAL_RUNTIME_TELEMETRY_UNAVAILABLE');}
        finally{lock.releaseLock();}
      }else console.log('TRIAL_RUNTIME_TELEMETRY_BUSY');
    }
  }
}
// Explicit operator invocation: independent of the four-minute scheduler gate.
function freezerManualCaptureDecision_(cfg,now,backoff) {
  var decision=freezerTrialTickDecision_(cfg,now);
  if(decision==='EARLY')decision='RUN';
  if(decision==='RUN'&&now<backoff.nextMs)return 'CAPTURE_COOLDOWN';
  return decision;
}
// The manual entry point is for the authenticated executing operator, not
// a viewer of an execute-as-owner web app.
function freezerManualCaptureOperator_() {
  try {
    var active=Session.getActiveUser().getEmail(),effective=Session.getEffectiveUser().getEmail();
    return !!active&&!!effective&&active.toLowerCase()===effective.toLowerCase();
  }catch(e){return false;}
}
function freezerCaptureNowStatus() {
  if(!freezerManualCaptureOperator_())return {status:'OPERATOR_AUTH_REQUIRED'};
  var lock=LockService.getScriptLock();
  if(!lock.tryLock(1000))return {status:'LOCK_BUSY'};
  try {
    var p=PropertiesService.getScriptProperties(),cfg=freezerReadTrialControl_(p);
    var now=Date.now(),backoff=freezerReadCaptureBackoff_(p);
    var status=freezerManualCaptureDecision_(cfg,now,backoff);
    if(status==='RUN'&&p.getProperty('FREEZER_RENEWAL_INTENT_V1'))status='RENEWAL_REVIEW_REQUIRED';
    return {status:status,retry_after_seconds:status==='CAPTURE_COOLDOWN'?Math.ceil((backoff.nextMs-now)/1000):0,
      scheduled_interval_ignored:true};
  }finally{lock.releaseLock();}
}
function freezerCaptureNow() {
  if(!freezerManualCaptureOperator_())return 'OPERATOR_AUTH_REQUIRED';
  console.log('MANUAL_CAPTURE_START');
  var result=freezerScheduledTrialTickCore_(true);
  console.log('MANUAL_CAPTURE_END status='+result);
  return result;
}
function freezerScheduledTrialTickCore_(manual) {
  var lock=LockService.getScriptLock(),id=null;
  if(!lock.tryLock(1000)){console.log('TRIAL_TICK_BUSY');return 'LOCK_BUSY';}
  var p=PropertiesService.getScriptProperties();
  try{
    var cfg=freezerReadTrialControl_(p),now=Date.now(),decision=freezerTrialTickDecision_(cfg,now);
    if(manual===true){
      decision=freezerManualCaptureDecision_(cfg,now,freezerReadCaptureBackoff_(p));
      if(decision==='RUN'&&p.getProperty('FREEZER_RENEWAL_INTENT_V1'))decision='RENEWAL_REVIEW_REQUIRED';
      if(decision!=='RUN'){console.log('MANUAL_CAPTURE_'+decision);return decision;}
    }
    if(decision==='INACTIVE'){freezerDeleteTrialTriggers_();return 'INACTIVE';}
    if(decision==='EXPIRED'){freezerStopTrialLocked_(p,'TIME_LIMIT');return 'EXPIRED';}
    if(decision!=='RUN'){console.log('TRIAL_TICK_'+decision);return decision;}
    var tab=freezerTrialTab_(false);
    if(tab.getLastRow()>=1001){freezerStopTrialLocked_(p,'ROW_LIMIT');return 'ROW_LIMIT';}
    id=Utilities.getUuid();
    // Apps Script normally limits one execution to 6 minutes. Reserve 7.
    cfg.lease={id:id,until:now+420000};cfg.nextAllowed=now+240000;
    p.setProperty('FREEZER_TRIAL_CONTROL_V1',JSON.stringify(cfg));
  }finally{lock.releaseLock();}
  try{
    if(p.getProperty('FREEZER_RENEWAL_INTENT_V1'))throw Error('RENEWAL_REVIEW_REQUIRED');
    var session=freezerVaultRead_(),raw=p.getProperty('FREEZER_RENEWAL_DUE_V1');
    var due=raw?JSON.parse(raw):null;
    // A successful capture first supplies the authenticated expiry estimate.
    if(due&&due.revision===session.revision&&Number.isFinite(due.dueMs)&&Date.now()>=due.dueMs){
      var renewal=freezerSessionRenewal_(id);
      if(renewal==='RENEWAL_APPROVAL_REQUIRED')throw Error('RENEWAL_APPROVAL_REQUIRED');
      if(renewal!=='RENEWAL_NOT_DUE'&&renewal!=='SESSION_RENEWED')throw Error('RENEWAL_REVIEW_REQUIRED');
    }
    return freezerIntegratedCheck_(true,id);
  }catch(e){
    var known=['RENEWAL_REVIEW_REQUIRED','RENEWAL_OUTCOME_UNCERTAIN','RENEWAL_APPROVAL_REQUIRED','TRIAL_LEASE_REJECTED','TRIAL_LOG_LIMIT_REACHED'];
    var reason=known.indexOf(e.message)>=0?e.message:'TRIAL_EXECUTION_ERROR';
    console.log('TRIAL_TICK_INCOMPLETE '+reason);
    if(lock.tryLock(10000)){
      try{
        var current=freezerReadTrialControl_(p);
        if(current&&current.lease&&current.lease.id===id){
          var log=freezerTrialTab_(false);
          if(log.getLastRow()>=1001)freezerStopTrialLocked_(p,'ROW_LIMIT');
          else freezerRecordTrialGap_(p,log,reason);
        }
      }finally{lock.releaseLock();}
    }else console.log('TRIAL_FAILURE_ROW_NOT_WRITTEN_LOCK_BUSY');
    return reason;
  }finally{
    if(lock.tryLock(10000)){
      try{
        var current=freezerReadTrialControl_(p);
        if(current&&current.lease&&current.lease.id===id){
          if(Date.now()>=current.ends)freezerStopTrialLocked_(p,'TIME_LIMIT');
          else{current.lease=null;p.setProperty('FREEZER_TRIAL_CONTROL_V1',JSON.stringify(current));}
        }
      }finally{lock.releaseLock();}
    }else console.log('TRIAL_LEASE_CLEANUP_DEFERRED');
  }
}
function freezerTestTrialScheduler() {
  freezerTestVisibilityRecovery();
  freezerTestCaptureBackoff();
  var t=1000000,s=null,n=0;
  var assert=function(x){if(!x)throw Error('TRIAL_POLICY_TEST_FAILED_'+n);n++;};
  var step=function(c,dt){var r=freezerTrialAlertStep_(s,c,t+dt,70,t);s=r.state;return r.events;};
  assert(step(80,0).length===0);
  assert(step(70,1000)[0]==='WOULD_ALERT_AT_OR_BELOW_THRESHOLD');
  assert(step(null,2000).length===0);
  assert(step(69,3000).length===0);
  assert(step(68,4000).length===0);
  assert(step(70,5000).length===0);
  assert(step(71,6000)[0]==='WOULD_REPORT_THRESHOLD_RECOVERED');
  assert(step(null,906001)[0]==='WOULD_ALERT_MONITORING_LOSS');
  assert(step(null,907000).length===0);
  assert(step(80,908000)[0]==='WOULD_REPORT_MONITORING_RESTORED');
  var cfg={active:true,ends:t+10000,nextAllowed:t+1000,lease:null};
  assert(freezerTrialTickDecision_(cfg,t)==='EARLY');
  assert(freezerTrialTickDecision_(cfg,t+1001)==='RUN');
  assert(freezerTrialTickDecision_(Object.assign({},cfg,{lease:{until:t+3000}}),t+1001)==='BUSY');
  assert(freezerTrialTickDecision_(cfg,t+10000)==='EXPIRED');
  assert(freezerTrialTickDecision_(null,t)==='INACTIVE');
  console.log('TRIAL_SCHEDULER_POLICY_SYNTHETIC_OK '+n+'/15');
}


// Regression suite: synthetic observations only; no capture, spreadsheet writes, or email.
function freezerTestMonitoringLossPolicy(){
  var t=Date.parse('2026-12-08T05:00:00Z'),n=0;
  var assert=function(v){if(!v)throw Error('MONITORING_LOSS_TEST_FAILED_'+n);n++;};
  var loss='WOULD_ALERT_MONITORING_LOSS',restored='WOULD_REPORT_MONITORING_RESTORED',
      temp='WOULD_ALERT_AT_OR_BELOW_THRESHOLD',normal='WOULD_REPORT_THRESHOLD_RECOVERED';
  var row=function(min,mag){
    var at=new Date(t+min*60000);
    var local=new Date(at.getTime()+28800000).toISOString().slice(0,19)+'+08:00';
    return [at.toISOString(),local,0,'0123456789abcdef','INTEGRATED_CHECK_COMPLETE','ALIGNMENT_OK',.9,
      'CLOCK_AGE_CANDIDATE_OK','ADVISORY_CANDIDATE','AVAILABLE_ADVISORY',mag];
  };
  var now=t+46*60000,rows=[row(26,80),row(31,80),row(36,82),row(41,81)];
  var stale={lastGood:t+26*60000,loss:false,low:false,lowStreak:0};
  var prior=freezerLatestTrialGood_(rows,t,now);
  assert(prior===t+41*60000);
  var fixed=freezerReconcileTrialHealth_(stale,prior,t,now);
  assert(fixed.changed&&fixed.state.lastGood===prior&&!fixed.state.loss);
  assert(stale.lastGood===t+26*60000);
  var r=freezerTrialAlertStep_(fixed.state,80,now,80,t);
  assert(r.events.length===1&&r.events[0]===temp);
  r=freezerTrialAlertStep_(stale,80,now,80,t);
  assert(r.events.length===1&&r.events[0]===temp&&!r.state.loss);
  r=freezerTrialAlertStep_(fixed.state,null,now,80,t);
  assert(r.events.length===0&&!r.state.loss);
  r=freezerTrialAlertStep_(r.state,null,prior+899999,80,t);
  assert(r.events.length===0);
  r=freezerTrialAlertStep_(r.state,null,prior+900000,80,t);
  assert(r.events.length===1&&r.events[0]===loss&&r.state.loss);
  r=freezerTrialAlertStep_(r.state,null,prior+1200000,80,t);
  assert(r.events.length===0&&r.state.loss);
  r=freezerTrialAlertStep_(r.state,80,prior+1500000,80,t);
  assert(r.events.length===2&&r.events[0]===restored&&r.events[1]===temp&&!r.state.loss);
  r=freezerTrialAlertStep_(r.state,80,prior+1800000,80,t);
  assert(r.events.length===0);
  r=freezerTrialAlertStep_(r.state,81,prior+2100000,80,t);
  assert(r.events.length===1&&r.events[0]===normal);
  var oldLoss={lastGood:t+26*60000,loss:true,low:true,lowStreak:1};
  var fixedLoss=freezerReconcileTrialHealth_(oldLoss,prior,t,now);
  assert(!fixedLoss.state.loss&&fixedLoss.state.low&&fixedLoss.state.lowStreak===1);
  assert(!freezerReconcileTrialHealth_(oldLoss,null,t,now).changed);
  assert(!freezerReconcileTrialHealth_(oldLoss,t+25*60000,t,now).changed);
  assert(freezerReconcileTrialHealth_(null,prior,t,now).state.lastGood===prior);
  assert(freezerTrialHealthKind_([loss,restored],true)==='restored');
  assert(freezerTrialHealthKind_([loss],true)===null);
  assert(freezerTrialHealthKind_([restored],false)===null);
  assert(freezerTrialHealthKind_([loss],false)==='loss');
  var bad=row(45,80);bad[7]='CLOCK_STALE';
  var missing=row(45,80);missing[9]='TEMPORARILY_UNAVAILABLE';
  var noDigits=row(45,null);
  var wrongFrame=row(45,80);wrongFrame[3]='';
  assert(freezerLatestTrialGood_(rows.concat([bad,missing,noDigits,wrongFrame,row(47,80)]),t,now)===prior);
  assert(freezerLatestTrialGood_([row(-1,80)],t,now)===null);
  var staleClock=row(45,80);staleClock[1]=row(41,80)[1];
  assert(freezerLatestTrialGood_(rows.concat([staleClock]),t,now)===prior);
  assert(freezerRecentTrialGood_({getLastRow:function(){return 1;}},t,now)===null);
  var bounded=freezerRecentTrialGood_({getLastRow:function(){return 140;},
    getRange:function(start,col,count,width){assert(start===117&&col===1&&count===24&&width===11);return {getValues:function(){return rows;}};}},t,now);
  assert(bounded===prior);
  console.log('TRIAL_MONITORING_LOSS_SYNTHETIC_OK '+n+'/26');
}

// Offline regression suite. Uses an in-memory property store; no mail, camera,
 // triggers, or actual script properties are changed.
function freezerTestThresholdAutoSync(){
  var n=0,assert=function(v){if(!v)throw Error('THRESHOLD_AUTO_SYNC_TEST_FAILED_'+n);n++;};
  var t=Date.parse('2026-12-08T05:00:00Z');
  var original={v:1,active:true,started:t,ends:t+259200000,nextAllowed:t+240000,
    threshold:80,email:'synthetic@example.com',spreadsheetId:'synthetic_123456',lease:{id:'test',until:t+420000}};
  var state={lastGood:t+1000,loss:true,low:true,lowStreak:2};
  var data={FREEZER_TRIAL_THRESHOLD:'79',FREEZER_TRIAL_CONTROL_V1:JSON.stringify(original),
    FREEZER_TRIAL_ALERT_V1:JSON.stringify(state),FREEZER_TRIAL_HEALTH_EMAIL:'1'},writes=0;
  var p={getProperty:function(k){return Object.prototype.hasOwnProperty.call(data,k)?data[k]:null;},
    setProperties:function(v,remove){assert(remove===false);writes++;Object.keys(v).forEach(function(k){data[k]=v[k];});}};
  assert(freezerTrialThresholdProperty_(p,original).status==='PENDING');
  assert(writes===0);
  var cfg=freezerSyncTrialThreshold_(p,original);
  assert(cfg.threshold===79&&original.threshold===80);
  assert(JSON.parse(data.FREEZER_TRIAL_CONTROL_V1).threshold===79);
  assert(JSON.stringify(Object.assign({},cfg,{threshold:80}))===JSON.stringify(original));
  assert(data.FREEZER_TRIAL_HEALTH_EMAIL==='1');
  var a=JSON.parse(data.FREEZER_TRIAL_ALERT_V1);
  assert(a.low===false&&a.lowStreak===0&&a.lastGood===state.lastGood&&a.loss===true);
  var r=freezerTrialAlertStep_(a,80,t+2000,cfg.threshold,t);
  assert(r.events.indexOf('WOULD_ALERT_AT_OR_BELOW_THRESHOLD')<0&&r.events.indexOf('WOULD_REPORT_MONITORING_RESTORED')>=0);
  r=freezerTrialAlertStep_(r.state,79,t+3000,cfg.threshold,t);
  assert(r.events.indexOf('WOULD_ALERT_AT_OR_BELOW_THRESHOLD')>=0);
  assert(freezerSyncTrialThreshold_(p,cfg)===cfg&&writes===1);
  assert(freezerTrialThresholdProperty_(p,cfg).status==='SYNCED');
  var bad=['-79','100','7.9','NaN','',' 79 ','79x'];
  bad.forEach(function(v){data.FREEZER_TRIAL_THRESHOLD=v;
    assert(freezerTrialThresholdProperty_(p,cfg).status==='INVALID_RETAINED');
    assert(freezerSyncTrialThreshold_(p,cfg)===cfg&&writes===1);});
  delete data.FREEZER_TRIAL_THRESHOLD;
  assert(freezerTrialThresholdProperty_(p,cfg).status==='MISSING_RETAINED');
  assert(freezerSyncTrialThreshold_(p,cfg)===cfg&&writes===1);
  data.FREEZER_TRIAL_THRESHOLD='80';
  cfg=freezerSyncTrialThreshold_(p,cfg);
  assert(cfg.threshold===80&&writes===2);
  r=freezerTrialAlertStep_(JSON.parse(data.FREEZER_TRIAL_ALERT_V1),80,t+4000,cfg.threshold,t);
  assert(r.events.indexOf('WOULD_ALERT_AT_OR_BELOW_THRESHOLD')>=0);
  delete data.FREEZER_TRIAL_ALERT_V1;
  data.FREEZER_TRIAL_THRESHOLD='78';
  cfg=freezerSyncTrialThreshold_(p,cfg);
  assert(cfg.threshold===78&&writes===3&&!Object.prototype.hasOwnProperty.call(data,'FREEZER_TRIAL_ALERT_V1'));
  console.log('TRIAL_THRESHOLD_AUTO_SYNC_SYNTHETIC_OK '+n+'/'+n);
}

// Configure only in private Script Properties, never commit recipient addresses.
function freezerValidTrialEmail_(v) {
  return typeof v==='string'&&v.length<=254&&/^[A-Za-z0-9.!#$%&'*+\/=?^_\x60{|}~-]+@[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)+$/.test(v);
}
function freezerTrialEmailConfig_(p) {
  var email=p.getProperty('FREEZER_TRIAL_ALERT_EMAIL');
  if(email===null)return null;
  var recipients=freezerParseTrialRecipients_(email);
  if(!recipients)throw Error('TRIAL_ALERT_EMAIL_INVALID');
  return recipients.join(',');
}
// Run only to enable or update email for an already-active trial.
// Retains the trial schedule, expiry, camera reference and logged observations.
function freezerEnableTrialEmail() {
  var lock=LockService.getScriptLock();
  if(!lock.tryLock(10000))throw Error('MONITOR_BUSY');
  try{
    var p=PropertiesService.getScriptProperties(),cfg=freezerReadTrialControl_(p);
    if(!cfg||Date.now()>=cfg.ends)throw Error('TRIAL_INACTIVE_USE_START');
    if(cfg.lease&&Date.now()<cfg.lease.until)throw Error('TRIAL_TICK_BUSY');
    var email=freezerTrialEmailConfig_(p),raw=p.getProperty('FREEZER_TRIAL_THRESHOLD');
    if(!email||raw===null||!/^\d{1,2}$/.test(raw))throw Error('TRIAL_EMAIL_OR_THRESHOLD_REQUIRED');
    if(MailApp.getRemainingDailyQuota()<freezerParseTrialRecipients_(email).length)throw Error('TRIAL_EMAIL_QUOTA_UNAVAILABLE');
    var changed=cfg.email!==email||cfg.threshold!==Number(raw);
    cfg.email=email;cfg.threshold=Number(raw);
    if(changed){
      var state=p.getProperty('FREEZER_TRIAL_ALERT_V1');
      if(state){var a=JSON.parse(state);a.low=false;a.lowStreak=0;p.setProperty('FREEZER_TRIAL_ALERT_V1',JSON.stringify(a));}
    }
    p.setProperty('FREEZER_TRIAL_CONTROL_V1',JSON.stringify(cfg));
    console.log('TRIAL_ADVISORY_EMAIL_ENABLED inclusive_threshold='+cfg.threshold+' recipients='+freezerParseTrialRecipients_(cfg.email).length+' production_monitoring=DISABLED');
  }finally{lock.releaseLock();}
}
// Use the in-memory frame associated with this exact qualified observation.
 // Never read the rolling Drive JPEG, request another capture, or expose an image URL.
function freezerAlertFrameBlob_(d,value,clock,fp){
  if(!d||d.fingerprint!==fp||!d.diagnostics||d.diagnostics.clock_candidate!==clock||
    !d.diagnostics.alignment||d.diagnostics.alignment.status!=='ALIGNMENT_OK'||
    !d.diagnostics.recognition||d.diagnostics.recognition.status!=='ADVISORY_CANDIDATE'||
    d.diagnostics.recognition.validated!==false||d.diagnostics.recognition.candidate!==value||
    !d.freshness||d.freshness.status!=='CLOCK_AGE_CANDIDATE_OK')throw Error('ALERT_FRAME_MISMATCH');
  var verified=freezerSnapshotBytes_(d);
  return Utilities.newBlob(verified.bytes,'image/jpeg','Freezer-alert-'+clock.slice(0,19).replace(/[^0-9T]/g,'')+'.jpg');
}
function freezerSendAdvisoryEmail_(p,cfg,value,clock,fp,frame) {
  if(!freezerParseTrialRecipients_(cfg.email)||!Number.isInteger(value)||value<0||value>cfg.threshold||
     !/^[a-f0-9]{16}$/.test(fp)||!/^\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d\+08:00$/.test(clock))
    return 'ADVISORY_EMAIL_NOT_SENT_INVALID_INPUT';
  // No resend after an ambiguous send. Record the intent before MailApp call.
  var journal={fingerprint:fp,started:Date.now(),status:'DISPATCH_INTENT'};
  try{
    if(MailApp.getRemainingDailyQuota()<freezerParseTrialRecipients_(cfg.email).length)return 'ADVISORY_EMAIL_NOT_SENT_QUOTA';
    p.setProperty('FREEZER_TRIAL_EMAIL_JOURNAL_V1',JSON.stringify(journal));
    var image=null;
    // A missing/rejected image must not prevent the temperature notification.
    try{image=freezerAlertFrameBlob_(frame,value,clock,fp);}
    catch(e){console.log('TRIAL_ALERT_IMAGE_UNAVAILABLE');}
    var msg=freezerEmailContent_('temperature',{threshold:cfg.threshold,spreadsheetId:cfg.spreadsheetId,value:value,
      clock:clock,hasFrame:!!image});
    var options=Object.assign(freezerTrialMailOptions_(cfg.email),{subject:msg.subject,body:msg.body,htmlBody:msg.htmlBody,name:'Freezer Monitor'});
    if(image)options.inlineImages={alertFrame:image};
    MailApp.sendEmail(options);
    console.log('TRIAL_ALERT_IMAGE '+(image?'INCLUDED':'OMITTED'));
    journal.status='MAILAPP_ACCEPTED';
    p.setProperty('FREEZER_TRIAL_EMAIL_JOURNAL_V1',JSON.stringify(journal));
    return 'ADVISORY_EMAIL_SUBMITTED';
  }catch(e){
    // Never print provider error text or the destination address.
    return 'ADVISORY_EMAIL_OUTCOME_UNCERTAIN';
  }
}


function freezerRuntimeStep_(state, trialStarted, start, finish) {
  if(![trialStarted,start,finish].every(Number.isFinite)||finish<start||start<trialStarted)throw Error('RUNTIME_SAMPLE_INVALID');
  var hour=Math.floor(finish/3600000);
  var s=state&&state.v===1&&state.trialStarted===trialStarted?state:{v:1,trialStarted:trialStarted,buckets:[],lastFinished:null};
  var buckets=s.buckets.filter(function(b){return b.hour>=hour-24&&b.hour<=hour;}).map(function(b){return Object.assign({},b);});
  var b=buckets.filter(function(x){return x.hour===hour;})[0];
  if(!b){b={hour:hour,count:0,totalMs:0,maxMs:0};buckets.push(b);}
  var ms=finish-start;b.count++;b.totalMs+=ms;b.maxMs=Math.max(b.maxMs,ms);
  return {v:1,trialStarted:trialStarted,buckets:buckets,lastFinished:Math.max(s.lastFinished||0,finish)};
}
function freezerRuntimeSummary_(s,now){
  var hour=Math.floor(now/3600000),b=s.buckets.filter(function(x){return x.hour>=hour-24&&x.hour<=hour;});
  var count=b.reduce(function(a,x){return a+x.count;},0);
  var total=b.reduce(function(a,x){return a+x.totalMs;},0);
  return {count:count,observedMinutes:Math.round(total/600)/100,meanSeconds:count?Math.round(total/count/10)/100:null,
    maxSeconds:b.length?Math.round(Math.max.apply(null,b.map(function(x){return x.maxMs;}))/10)/100:null,
    projectedMinutesPerDay:count?Math.round(total/count*288/600)/100:null,lastFinished:s.lastFinished};
}

// Manual, read-only summary. Measures this scheduler, not other project triggers.
// Hour-bucket rounding can include up to one extra hour of historical samples.
function freezerTrialRuntimeStatus() {
  var p=PropertiesService.getScriptProperties(),cfg=freezerReadTrialControl_(p),raw=p.getProperty('FREEZER_TRIAL_RUNTIME_V1');
  if(!raw){console.log('TRIAL_RUNTIME_NO_SAMPLES');return;}
  var s=JSON.parse(raw);
  if(cfg&&s.trialStarted!==cfg.started){console.log('TRIAL_RUNTIME_NO_SAMPLES');return;}
  var q=freezerRuntimeSummary_(s,Date.now());
  console.log('TRIAL_RUNTIME count='+q.count+' observed_minutes='+q.observedMinutes+
    ' mean_seconds='+q.meanSeconds+' max_seconds='+q.maxSeconds+
    ' projected_minutes_per_day='+q.projectedMinutesPerDay+
    ' last_finished_utc='+new Date(q.lastFinished).toISOString()+
    ' scope=THIS_SCHEDULER_ONLY quota_estimate=NOT_PROVIDER_METER');
}

// Explicit manual test to the configured recipient. Never generates a fake
// temperature, changes alert state, modifies the threshold, or captures a frame.
function freezerTestAdvisoryEmail() {
  var lock=LockService.getScriptLock();
  if(!lock.tryLock(10000))throw Error('MONITOR_BUSY');
  try{
    var p=PropertiesService.getScriptProperties(),cfg=freezerReadTrialControl_(p);
    if(!cfg||Date.now()>=cfg.ends||!freezerParseTrialRecipients_(cfg.email))
      throw Error('ACTIVE_TRIAL_EMAIL_REQUIRED');
    if(cfg.lease&&Date.now()<cfg.lease.until)throw Error('TRIAL_TICK_BUSY');
    var raw=p.getProperty('FREEZER_TRIAL_TEST_EMAIL_V1'),prior=raw?JSON.parse(raw):null;
    if(prior&&prior.trialStarted===cfg.started){
      console.log('TRIAL_TEST_EMAIL_ALREADY_ATTEMPTED id='+prior.id+' state='+prior.status);
      return;
    }
    if(MailApp.getRemainingDailyQuota()<freezerParseTrialRecipients_(cfg.email).length)throw Error('TRIAL_EMAIL_QUOTA_UNAVAILABLE');
    var id=Utilities.getUuid().slice(0,8),j={trialStarted:cfg.started,id:id,status:'DISPATCH_INTENT',started:Date.now()};
    p.setProperty('FREEZER_TRIAL_TEST_EMAIL_V1',JSON.stringify(j));
    try{
      MailApp.sendEmail(Object.assign(freezerTrialMailOptions_(cfg.email),{subject:'Freezer camera TEST — '+id,
        body:'TEST ONLY — no temperature excursion detected or simulated.\n\n'+
          'This message tests the configured notification route of the experimental freezer camera trial.\n'+
          'Advisory threshold: displayed magnitude '+cfg.threshold+' or lower.\n'+
          'Test ID: '+id+'\n\nNo actual temperature reading is included. Continue official freezer monitoring.'}));
      j.status='MAILAPP_ACCEPTED';p.setProperty('FREEZER_TRIAL_TEST_EMAIL_V1',JSON.stringify(j));
      console.log('TRIAL_TEST_EMAIL_SUBMITTED id='+id+' inbox_delivery=UNVERIFIED');
    }catch(e){
      console.log('TRIAL_TEST_EMAIL_OUTCOME_UNCERTAIN id='+id+' no_automatic_retry=true');
    }
  }finally{lock.releaseLock();}
}
function freezerTestRuntimeTelemetry() {
  var start=3600000*100,s=null,n=0;
  var ok=function(x){if(!x)throw Error('RUNTIME_TELEMETRY_TEST_'+n);n++;};
  s=freezerRuntimeStep_(s,start,start,start+15000);
  s=freezerRuntimeStep_(s,start,start+300000,start+310000);
  var q=freezerRuntimeSummary_(s,start+310000);
  ok(q.count===2);ok(q.meanSeconds===12.5);ok(q.maxSeconds===15);
  ok(q.projectedMinutesPerDay===60);ok(q.observedMinutes===.42);
  s=freezerRuntimeStep_(s,start,start+26*3600000,start+26*3600000+20000);
  q=freezerRuntimeSummary_(s,start+26*3600000+20000);ok(q.count===1);ok(q.meanSeconds===20);
  s=freezerRuntimeStep_(s,start+27*3600000,start+27*3600000,start+27*3600000+1000);
  ok(s.buckets.length===1);ok(s.trialStarted===start+27*3600000);
  console.log('TRIAL_RUNTIME_TELEMETRY_SYNTHETIC_OK '+n+'/9');
}


function freezerEmailContent_(kind,x){
  var esc=function(v){return String(v==null?'':v).replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;').replace(/"/g,'&quot;').replace(/'/g,'&#39;');};
  if(['temperature','test','loss','restored'].indexOf(kind)<0)throw Error('EMAIL_KIND_INVALID');
  if(!Number.isInteger(x.threshold)||x.threshold<0||x.threshold>99||typeof x.spreadsheetId!=='string'||!/^[A-Za-z0-9_-]{10,100}$/.test(x.spreadsheetId))throw Error('EMAIL_CONFIG_INVALID');
  var temp=kind==='temperature',test=kind==='test',loss=kind==='loss';
  if(temp&&(!Number.isInteger(x.value)||x.value<0||x.value>x.threshold))throw Error('EMAIL_VALUE_INVALID');
  var title=temp?'Temperature alert':test?'Notification test':loss?'Camera monitoring interrupted':'Camera monitoring restored';
  var accent=temp?'#b91c1c':loss?'#a16207':test?'#1d4ed8':'#047857';
  var pale=temp?'#fef2f2':loss?'#fffbeb':test?'#eff6ff':'#ecfdf5';
  var big=temp?'-'+x.value+'°C':test?'TEST':loss?'UNAVAILABLE':'RESTORED';
  var subtitle=temp?'Freezer display reading':test?'Test only — no actual alert':loss?'No usable reading for at least 15 minutes':'Usable camera readings have resumed';
  var message=temp?'Check the freezer immediately using the independent thermometer. Follow your laboratory’s response procedure if needed.':test?'This message confirms the notification route. No action is required.':loss?'Check the freezer using the independent thermometer, then check the camera and connection. A missing reading does not confirm a temperature excursion.':'Continue routine freezer checks using the independent thermometer.';
  var footer='Camera-based advisory only. Continue official freezer monitoring.';
  var url='https://docs.google.com/spreadsheets/d/'+x.spreadsheetId+'/edit';
  var clock='Unavailable';
  var m=typeof x.clock==='string'&&x.clock.match(/^(\d{4})-(\d\d)-(\d\d)T(\d\d):(\d\d):(\d\d)\+08:00$/);
  if(m&&Number.isFinite(Date.parse(x.clock))){
    var month=['Jan','Feb','Mar','Apr','May','Jun','Jul','Aug','Sep','Oct','Nov','Dec'][Number(m[2])-1];
    if(month)clock=month+' '+Number(m[3])+', '+m[1]+' · '+(Number(m[4])%12||12)+':'+m[5]+':'+m[6]+' '+(Number(m[4])<12?'AM':'PM')+' PHT';
  }
  var metric=function(label,val){return '<tr><td style="padding:10px 0;border-bottom:1px solid #e2e8f0;color:#64748b;font-size:13px">'+esc(label)+'</td><td align="right" style="padding:10px 0 10px 12px;border-bottom:1px solid #e2e8f0;font-size:14px;color:#0f172a;font-weight:600">'+esc(val)+'</td></tr>';};
  var details=temp?metric('Alert threshold','-'+x.threshold+'°C or warmer')+metric('Captured at',clock):test?metric('Test reference',x.id||''):clock!=='Unavailable'?metric('Observed at',clock):'';
  var frameSection=temp?(x.hasFrame===true?
    '<div style="margin-top:16px;font-size:13px;font-weight:bold;color:#334155">Camera capture</div>'+
    '<img src="cid:alertFrame" alt="Camera frame associated with this alert" width="480" style="display:block;width:100%;max-width:480px;height:auto;margin-top:8px;border-radius:8px;border:1px solid #dbe3ed">'+
    '<div style="font-size:12px;line-height:1.4;color:#64748b;margin-top:6px">Frame captured at '+esc(clock)+'</div>':
    '<p style="font-size:12px;color:#64748b;margin:12px 0 0">Camera image unavailable for this alert.</p>'):'';
  var html='<!doctype html><html><body style="margin:0;padding:0;background:#eef2f6;font-family:Arial,Helvetica,sans-serif;color:#0f172a;">'+
    '<table role="presentation" width="100%" cellspacing="0" cellpadding="0" style="background:#eef2f6"><tr><td align="center" style="padding:16px 10px">'+
    '<table role="presentation" width="100%" cellspacing="0" cellpadding="0" style="max-width:520px;background:#ffffff;border:1px solid #dbe3ed;border-radius:12px;overflow:hidden">'+
    '<tr><td style="background:#13253c;color:#ffffff;padding:18px 20px"><div style="font-size:11px;letter-spacing:1.6px;font-weight:bold;color:#b9d2ed">FREEZER MONITOR</div><div style="font-size:22px;font-weight:bold;margin-top:6px">'+esc(title)+'</div></td></tr>'+
    '<tr><td style="padding:18px 20px"><div style="background:'+pale+';border-left:4px solid '+accent+';border-radius:8px;padding:16px 10px;text-align:center">'+
    '<div style="font-size:'+(temp?'56':loss?'25':'30')+'px;font-weight:bold;line-height:1.15;color:'+accent+'">'+esc(big)+'</div>'+
    '<div style="font-size:13px;color:#475569;line-height:1.5;margin-top:6px">'+esc(subtitle)+'</div></div>'+
    (details?'<table role="presentation" width="100%" cellspacing="0" cellpadding="0" style="margin-top:10px">'+details+'</table>':'')+
    '<p style="font-size:15px;line-height:1.55;margin:18px 0;color:#334155">'+esc(message)+'</p>'+
    frameSection+
    '<table role="presentation" cellspacing="0" cellpadding="0" width="100%"><tr><td align="center" bgcolor="#1d4ed8" style="border-radius:8px"><a href="'+esc(url)+'" style="display:block;padding:13px 16px;color:#ffffff;text-decoration:none;font-size:15px;font-weight:bold">View monitoring log &rarr;</a></td></tr></table>'+
    '<p style="font-size:12px;line-height:1.5;color:#64748b;margin:16px 0 0">'+esc(footer)+'</p></td></tr></table></td></tr></table></body></html>';
  var subject=temp?'Freezer alert: -'+x.value+'°C (threshold reached)':test?'Freezer Monitor — notification test '+(x.id||''):'Freezer Monitor — '+(loss?'camera monitoring interrupted':'camera monitoring restored');
  var body=title+'\n\n'+(temp?'Freezer display reading: -'+x.value+'°C\nAlert threshold: -'+x.threshold+'°C or warmer\nCaptured at: '+clock+'\n':subtitle+'\n'+(test?'Test reference: '+(x.id||'')+'\n':clock!=='Unavailable'?'Observed at: '+clock+'\n':''))+'\n'+message+(temp?(x.hasFrame===true?'\n\nCamera capture: included in the HTML email.':'\n\nCamera image unavailable for this alert.'):'')+'\n\nMonitoring log: '+url+'\n\n'+footer;
  return {subject:subject,body:body,htmlBody:html};
}

// One new HTML-preview email per trial, independent of the previous plain-text test.
function freezerTestHtmlAdvisoryEmail() {
  var lock=LockService.getScriptLock();
  if(!lock.tryLock(10000))throw Error('MONITOR_BUSY');
  try{
    var p=PropertiesService.getScriptProperties(),cfg=freezerReadTrialControl_(p);
    if(!cfg||Date.now()>=cfg.ends||!freezerParseTrialRecipients_(cfg.email))throw Error('ACTIVE_TRIAL_EMAIL_REQUIRED');
    if(cfg.lease&&Date.now()<cfg.lease.until)throw Error('TRIAL_TICK_BUSY');
    var key='FREEZER_TRIAL_HTML_TEST_V1',raw=p.getProperty(key),old=raw?JSON.parse(raw):null;
    if(old&&old.trialStarted===cfg.started){console.log('HTML_TEST_ALREADY_ATTEMPTED id='+old.id+' state='+old.status);return;}
    if(MailApp.getRemainingDailyQuota()<freezerParseTrialRecipients_(cfg.email).length)throw Error('TRIAL_EMAIL_QUOTA_UNAVAILABLE');
    var id=Utilities.getUuid().slice(0,8),j={trialStarted:cfg.started,id:id,status:'DISPATCH_INTENT',started:Date.now()};
    var msg=freezerEmailContent_('test',{threshold:cfg.threshold,spreadsheetId:cfg.spreadsheetId,id:id});
    p.setProperty(key,JSON.stringify(j));
    try{
      MailApp.sendEmail(Object.assign(freezerTrialMailOptions_(cfg.email),{subject:msg.subject,body:msg.body,htmlBody:msg.htmlBody,name:'Freezer Monitor'}));
      j.status='MAILAPP_ACCEPTED';p.setProperty(key,JSON.stringify(j));
      console.log('TRIAL_HTML_TEST_SUBMITTED id='+id+' inbox_delivery=UNVERIFIED');
    }catch(e){console.log('TRIAL_HTML_TEST_OUTCOME_UNCERTAIN id='+id);}
  }finally{lock.releaseLock();}
}


function freezerTrialReview_(rows,threshold){
  var out={rows:0,captured:0,usable:0,qualified:0,missing:0,reviewed:0,correct:0,thresholdReviewed:0,thresholdCorrect:0,maxGapSeconds:0,latestUtc:null,lastUsableUtc:null,revisions:[]};
  var prev=null;
  for(var i=0;i<rows.length;i++){
    var r=rows[i],when=typeof r[0]==='string'?Date.parse(r[0]):NaN;
    if(!Number.isFinite(when))continue;
    out.rows++;
    if(prev!==null&&when>prev)out.maxGapSeconds=Math.max(out.maxGapSeconds,Math.round((when-prev)/1000));
    prev=when;out.latestUtc=new Date(when).toISOString();
    if(r[4]==='INTEGRATED_CHECK_COMPLETE')out.captured++;
    if(r[9]==='AVAILABLE_ADVISORY'&&Number.isInteger(r[10])&&r[10]>=0&&r[10]<=99){out.usable++;out.lastUsableUtc=out.latestUtc;}
    else out.missing++;
    var raw=r[14],ref=r[12];
    if(Number.isInteger(raw)&&raw>=0&&raw<=99){
      out.qualified++;
      if(Number.isInteger(ref)&&ref>=0&&ref<=99){
        out.reviewed++;
        if(raw===ref)out.correct++;
        if(raw<=threshold||ref<=threshold){out.thresholdReviewed++;if((raw<=threshold)===(ref<=threshold))out.thresholdCorrect++;}
      }
    }
    if(Number.isInteger(r[11])&&r[11]>0&&out.revisions.indexOf(r[11])<0)out.revisions.push(r[11]);
  }
  out.accuracy=out.reviewed?Math.round(10000*out.correct/out.reviewed)/100:null;
  return out;
}

// Optional health notifications are independent of the 79 temperature rule.
// Explicit opt-in required via the private project property.
function freezerSendTrialHealthEmail_(p,cfg,kind,clock) {
  if(['loss','restored'].indexOf(kind)<0||!freezerParseTrialRecipients_(cfg.email))
    return 'HEALTH_EMAIL_INPUT_REJECTED';
  var key='FREEZER_TRIAL_HEALTH_EMAIL_JOURNAL_V1',journal={kind:kind,started:Date.now(),status:'DISPATCH_INTENT'};
  try{
    if(MailApp.getRemainingDailyQuota()<freezerParseTrialRecipients_(cfg.email).length)return 'HEALTH_EMAIL_QUOTA_UNAVAILABLE';
    var msg=freezerEmailContent_(kind,{threshold:cfg.threshold,spreadsheetId:cfg.spreadsheetId,clock:clock});
    p.setProperty(key,JSON.stringify(journal));
    MailApp.sendEmail(Object.assign(freezerTrialMailOptions_(cfg.email),{subject:msg.subject,body:msg.body,htmlBody:msg.htmlBody,name:'Freezer Monitor'}));
    journal.status='MAILAPP_ACCEPTED';p.setProperty(key,JSON.stringify(journal));
    return 'HEALTH_EMAIL_SUBMITTED';
  }catch(e){return 'HEALTH_EMAIL_OUTCOME_UNCERTAIN';}
}
function freezerTrialReviewStatus() {
  var p=PropertiesService.getScriptProperties(),cfg=freezerReadTrialControl_(p);
  var tab=freezerTrialTab_(false),last=tab.getLastRow();
  if(last>1001)throw Error('TRIAL_LOG_LIMIT_REACHED');
  var rows=last>1?tab.getRange(2,1,last-1,17).getValues():[];
  var threshold=cfg?cfg.threshold:Number(p.getProperty('FREEZER_TRIAL_THRESHOLD')||79);
  var q=freezerTrialReview_(rows,threshold);
  console.log('TRIAL_REVIEW rows='+q.rows+' captured='+q.captured+' usable='+q.usable+
    ' unavailable_or_recovering='+q.missing+' max_observed_gap_seconds='+q.maxGapSeconds+
    ' latest_utc='+q.latestUtc+' last_usable_utc='+q.lastUsableUtc+' revisions='+q.revisions.join(','));
  console.log('TRIAL_RECOGNITION_REVIEW paired='+q.reviewed+' exact_matches='+q.correct+
    ' accuracy_percent='+(q.accuracy===null?'NOT_MEASURED':q.accuracy)+
    ' threshold_cases='+q.thresholdReviewed+' threshold_agreements='+q.thresholdCorrect+
    ' reference_source=MANUAL_COLUMN_M production_validation=false');
  var due=p.getProperty('FREEZER_RENEWAL_DUE_V1');
  if(due){var d=JSON.parse(due);console.log('TRIAL_RENEWAL_DUE revision='+d.revision+' due_utc='+new Date(d.dueMs).toISOString());}
  freezerTrialRuntimeStatus();
}


function freezerParseTrialRecipients_(v) {
  if(typeof v!=='string'||v.length>3000)return null;
  var parts=v.split(/[,;]/),out=[],seen={};
  if(parts.length>20)return null;
  for(var i=0;i<parts.length;i++){
    var address=parts[i].trim();
    if(!freezerValidTrialEmail_(address))return null;
    var key=address.toLowerCase();
    if(!Object.prototype.hasOwnProperty.call(seen,key)){seen[key]=true;out.push(address);}
  }
  return out.length>=1&&out.length<=10?out:null;
}
function freezerTrialMailOptions_(addresses) {
  var list=freezerParseTrialRecipients_(addresses);
  if(!list)throw Error('TRIAL_ALERT_EMAIL_INVALID');
  var options={to:list[0]};
  if(list.length>1)options.bcc=list.slice(1).join(',');
  return options;
}

// Explicit test for the currently configured recipient group, once per group
// per trial. BCC keeps additional addresses private. No temperature is faked.
function freezerTestRecipientList() {
  var lock=LockService.getScriptLock();
  if(!lock.tryLock(10000))throw Error('MONITOR_BUSY');
  try {
    var p=PropertiesService.getScriptProperties(),cfg=freezerReadTrialControl_(p);
    if(!cfg||Date.now()>=cfg.ends||!freezerParseTrialRecipients_(cfg.email))
      throw Error('ACTIVE_TRIAL_EMAIL_REQUIRED');
    if(cfg.lease&&Date.now()<cfg.lease.until)throw Error('TRIAL_TICK_BUSY');
    var list=freezerParseTrialRecipients_(cfg.email);
    var key='FREEZER_TRIAL_RECIPIENT_TESTS_V1';
    var raw=p.getProperty(key),j=raw?JSON.parse(raw):null;
    if(!j||j.trialStarted!==cfg.started)j={trialStarted:cfg.started,attempts:{}};
    var hash=Utilities.computeDigest(Utilities.DigestAlgorithm.SHA_256,list.map(function(x){return x.toLowerCase();}).sort().join(','))
      .map(function(b){return ('0'+((b+256)%256).toString(16)).slice(-2);}).join('');
    if(j.attempts[hash]){console.log('RECIPIENT_TEST_ALREADY_ATTEMPTED recipients='+list.length+' state='+j.attempts[hash].status);return;}
    if(Object.keys(j.attempts).length>=10)throw Error('RECIPIENT_TEST_LIMIT_REACHED');
    if(MailApp.getRemainingDailyQuota()<list.length)throw Error('TRIAL_EMAIL_QUOTA_UNAVAILABLE');
    var id=Utilities.getUuid().slice(0,8);
    var msg=freezerEmailContent_('test',{threshold:cfg.threshold,spreadsheetId:cfg.spreadsheetId,id:id});
    j.attempts[hash]={id:id,status:'DISPATCH_INTENT'};
    p.setProperty(key,JSON.stringify(j));
    try{
      MailApp.sendEmail(Object.assign(freezerTrialMailOptions_(cfg.email),{subject:msg.subject,body:msg.body,htmlBody:msg.htmlBody,name:'Freezer Monitor'}));
      j.attempts[hash].status='MAILAPP_ACCEPTED';
      p.setProperty(key,JSON.stringify(j));
      console.log('RECIPIENT_TEST_SUBMITTED recipients='+list.length+' id='+id+' inbox_delivery=UNVERIFIED');
    }catch(e){console.log('RECIPIENT_TEST_OUTCOME_UNCERTAIN id='+id+' no_automatic_retry=true');}
  }finally{lock.releaseLock();}
}


function freezerTrialDiagnosticReason_(d,reason){
  var retry=d&&d.capture_retry,decoder=d&&d.decoder_reason;
  var allowed=['UPSTREAM_RATE_LIMIT','UPSTREAM_ACCESS_REJECTED','UPSTREAM_NOT_FOUND','UPSTREAM_UNAVAILABLE','UPSTREAM_TIMEOUT','UPSTREAM_CONNECTION_FAILED','PROTOCOL_BLOCKED','STREAM_FORMAT_INVALID','STREAM_PROBE_FAILED','FFMPEG_NONZERO_EXIT','DECODER_TIMEOUT','DECODER_START_FAILED','EMPTY_FRAME','JPEG_INVALID'];
  var known=allowed.indexOf(decoder)>=0;
  // A completed capture can still fail recognition. Record that failure even
  // when transport recovery succeeded; never describe it as NO_ERROR.
  if(d&&d.status==='INTEGRATED_CHECK_COMPLETE'){
    var diag=d.diagnostics||{},alignment=diag.alignment||{},fresh=d.freshness||{},digits=diag.recognition||{};
    if(alignment.status==='ALIGNMENT_FAILED')return 'ALIGNMENT_FAILED';
    if(diag.status==='DIAGNOSTICS_UNAVAILABLE')return 'DISPLAY_DIAGNOSTICS_UNAVAILABLE';
    if(['CLOCK_STALE','CLOCK_NOT_ADVANCING','CLOCK_IN_FUTURE','CLOCK_UNREADABLE_OR_INVALID'].indexOf(fresh.status)>=0)return fresh.status;
    if(digits.status==='DIGIT_PAIR_UNCERTAIN')return 'DIGIT_PAIR_UNCERTAIN';
  }
  if(d&&d.transport_recovered===true&&d.status==='INTEGRATED_CHECK_COMPLETE')return retry&&retry.status==='RETRY_SUCCEEDED'?'NETWORK_RECOVERED_RETRY_SUCCEEDED':'NETWORK_RESPONSE_RECOVERED';
  if(retry&&[2,3].indexOf(retry.attempts)>=0&&retry.status==='RETRY_SUCCEEDED'&&d.status==='INTEGRATED_CHECK_COMPLETE')return 'RETRY_SUCCEEDED_AFTER_NOT_FOUND';
  if(retry&&[2,3].indexOf(retry.attempts)>=0&&retry.status==='RETRY_FAILED')return known?'RETRY_FAILED_'+decoder:'RETRY_FAILED';
  if(retry&&retry.attempts===1&&retry.status==='RETRY_BUDGET_EXHAUSTED')return 'RETRY_BUDGET_EXHAUSTED';
  return known?decoder:reason||'NO_ERROR';
}
function freezerTickAuditStep_(old,trialStarted,started,finished,outcome){
  if(![trialStarted,started,finished].every(Number.isFinite)||started<trialStarted||finished<started||typeof outcome!=='string'||! /^[A-Z_]{1,64}$/.test(outcome))throw Error('TICK_AUDIT_SAMPLE_INVALID');
  var rows=old&&old.v===1&&old.trialStarted===trialStarted&&Array.isArray(old.rows)?old.rows.slice():[];
  rows.push({started:started,finished:finished,outcome:outcome});
  rows.sort(function(a,b){return a.started-b.started;});
  return {v:1,trialStarted:trialStarted,rows:rows.slice(-30)};
}

// Read-only, bounded audit of completed trigger invocations. Missing time
// intervals are evidence of a gap, not proof that Google skipped a trigger.
function freezerTrialSchedulerAudit(){
  var p=PropertiesService.getScriptProperties(),raw=p.getProperty('FREEZER_TRIAL_TICK_AUDIT_V1');
  if(!raw){console.log('TRIAL_TICK_AUDIT_NO_SAMPLES');return;}
  var s=JSON.parse(raw),cfg=freezerReadTrialControl_(p);
  if(cfg&&s.trialStarted!==cfg.started){console.log('TRIAL_TICK_AUDIT_NO_SAMPLES');return;}
  var prev=null;
  (s.rows||[]).forEach(function(x){
    var gap=prev===null?null:Math.round((x.started-prev)/1000);
    console.log('TRIAL_TICK_AUDIT utc='+new Date(x.started).toISOString()+' status='+x.outcome+
      ' elapsed_seconds='+Math.round((x.finished-x.started)/1000)+' start_gap_seconds='+(gap===null?'UNKNOWN':gap)+
      ' gap_review='+(gap!==null&&gap>450?'REQUIRED':'NO'));
    prev=x.started;
  });
}


// Exactly one capture dispatch; subsequent calls only query the receipt endpoint.
function freezerTransportExceptionKind_(e){
  // Only bounded classifications, never exception text (which may contain a URL).
  var m=String(e&&e.message||'').toLowerCase();
  if(/quota|too many times|service invoked too many|limit exceeded|bandwidth limit/.test(m))return 'FETCH_QUOTA';
  if(/permission|not authorized|authorization is required|insufficient scope|access denied/.test(m))return 'FETCH_PERMISSION';
  if(/unexpected error|internal error|backend error/.test(m))return 'FETCH_INTERNAL';
  if(/invalid argument|invalid url|malformed url/.test(m))return 'FETCH_INVALID_ARGUMENT';
  if(/timed? out|timeout|deadline/.test(m))return 'FETCH_TIMEOUT';
  if(/dns|resolve|name resolution/.test(m))return 'FETCH_DNS';
  if(/certificate|ssl|tls/.test(m))return 'FETCH_TLS';
  if(/connection|network|address unavailable|socket/.test(m))return 'FETCH_CONNECTION';
  return 'FETCH_EXCEPTION';
}
function freezerTransportReceipt_(id,send,lookup,wait,now,trace){
  var began=now(),r=null,attempts=0,last='NO_RESPONSE',initial='NO_RESPONSE';
  var emit=function(stage,detail){if(trace)trace(stage,detail);};
  var complete=function(x){return x&&x.code===200&&x.data&&x.data.request_id===id;};
  var describe=function(x){
    if(!x)return 'NO_RESPONSE';
    if(x.error)return x.error;
    if(!Number.isInteger(x.code)||x.code<100||x.code>599)return 'INVALID_HTTP_STATUS';
    if(x.code===200&&!complete(x))return x.data?'RESPONSE_ID_MISMATCH':'INVALID_RESPONSE';
    var states=['REQUEST_RUNNING','REQUEST_UNKNOWN','REQUEST_FAILED','REQUEST_CONFLICT','REQUEST_EXPIRED','RECEIPT_CAPACITY','UNAUTHORIZED','STAGING_NOT_CONFIGURED','NOT_FOUND','REQUEST_LOOKUP_REJECTED','INTEGRATED_CHECK_REJECTED'];
    var state=x.data&&states.indexOf(x.data.status)>=0?x.data.status:'';
    return 'HTTP_'+x.code+(state?'_'+state:'');
  };
  var read=function(fn,stage){
    var x;
    try{x=fn();}catch(e){x={error:freezerTransportExceptionKind_(e)};}
    last=describe(x);emit(stage,last);return x;
  };
  var retryable=function(x,lookupPhase){
    return !x||!!x.error||(lookupPhase?[200,202,404,408,429,500,502,503,504]:[200,202,408,429,500,502,503,504]).indexOf(x.code)>=0;
  };
  r=read(send,'DISPATCH');initial=last;
  if(complete(r))return {data:r.data,recovered:false,reason:null};
  if(!retryable(r,false))return {data:null,reason:'TRANSPORT_'+last};
  // Never repeat the capture POST. Poll only the original request ID.
  // Four bounded polls (2,5,10,20 seconds); do not start a poll after 90s.
  var delays=[2000,5000,10000,20000];
  for(var i=0;i<delays.length;i++){
    var delay=delays[i];
    if(now()-began+delay>=90000)break;
    wait(delay);
    if(now()-began>=90000)break;
    attempts++;
    r=read(lookup,'RECEIPT_'+attempts);
    if(complete(r))return {data:r.data,recovered:true,reason:null};
    if(!retryable(r,true))return {data:null,reason:'TRANSPORT_'+last};
  }
  emit('RECOVERY_END','initial='+initial+' last='+last+' attempts='+attempts);
  return {data:null,reason:attempts?'NETWORK_RECEIPT_'+last:'NETWORK_RECOVERY_BUDGET_EXHAUSTED'};
}
function freezerRecheckReceiptFreshness_(d,now){
  var f=d.freshness;
  if(!f||f.status!=='CLOCK_AGE_CANDIDATE_OK')return;
  var clock=d.diagnostics&&d.diagnostics.clock_candidate;
  var t=typeof clock==='string'&&/^\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d\+08:00$/.test(clock)?Date.parse(clock):NaN;
  if(!Number.isFinite(t)){f.status='CLOCK_UNREADABLE_OR_INVALID';return;}
  var age=(now-t)/1000;
  f.age_seconds=Math.round(age*10)/10;
  if(age>180)f.status='CLOCK_STALE';
  else if(age< -10)f.status='CLOCK_IN_FUTURE';
}

// Shared byte/identity validation for the rolling snapshot and alert image.
function freezerSnapshotBytes_(d){
  if(!d||d.status!=='INTEGRATED_CHECK_COMPLETE'||typeof d.image_b64!=='string'||
    d.image_b64.length>1333336||! /^[A-Za-z0-9+/]+={0,2}$/.test(d.image_b64)||
    !Number.isInteger(d.jpeg_bytes)||d.jpeg_bytes<4||d.jpeg_bytes>1000000||
    !/^[a-f0-9]{16}$/.test(d.fingerprint))throw Error('SNAPSHOT_RESPONSE_INVALID');
  var b=Utilities.base64Decode(d.image_b64);
  if(b.length!==d.jpeg_bytes||(b[0]&255)!==255||(b[1]&255)!==216||
    (b[b.length-2]&255)!==255||(b[b.length-1]&255)!==217)throw Error('SNAPSHOT_JPEG_INVALID');
  var hash=Utilities.computeDigest(Utilities.DigestAlgorithm.SHA_256,b).map(function(x){return ('0'+(x&255).toString(16)).slice(-2);}).join('');
  if(hash.slice(0,16)!==d.fingerprint)throw Error('SNAPSHOT_HASH_MISMATCH');
  return {bytes:b,hash:hash};
}
// Overwrite one existing private JPEG; no new capture, file, or trigger.
function freezerPublishTrialSnapshot_(p,d){
  var verified=freezerSnapshotBytes_(d),b=verified.bytes,hash=verified.hash;
  var id=p.getProperty('FREEZER_CALIBRATION_FILE_ID');
  if(!id||!/^[A-Za-z0-9_-]{10,100}$/.test(id)||typeof Drive==='undefined')throw Error('SNAPSHOT_TARGET_REQUIRED');
  var file=DriveApp.getFileById(id);
  if(file.isTrashed()||file.getMimeType()!=='image/jpeg'||file.getName()!=='Freezer-calibration-latest.jpg'||
    file.getSharingAccess()!==DriveApp.Access.PRIVATE||file.getEditors().length||file.getViewers().length)
      throw Error('SNAPSHOT_TARGET_NOT_PRIVATE');
  var updated=Drive.Files.update({},id,Utilities.newBlob(b,'image/jpeg','Freezer-calibration-latest.jpg'),
    {fields:'id,size,sha256Checksum,headRevisionId',keepRevisionForever:false});
  if(updated.id!==id||Number(updated.size)!==b.length||updated.sha256Checksum!==hash||
     typeof updated.headRevisionId!=='string')throw Error('SNAPSHOT_UPDATE_UNVERIFIED');
  console.log('TRIAL_SNAPSHOT_PUBLISHED fingerprint='+d.fingerprint+' bytes='+b.length+' validated=false');
  // Bound maintenance cost: at most one page and two unpinned obsolete revisions per capture.
  // Never delete the current or a pinned revision.
  try{
    var page=Drive.Revisions.list(id,{fields:'revisions(id,keepForever),nextPageToken',pageSize:100});
    (page.revisions||[]).filter(function(v){return v.id!==updated.headRevisionId&&v.keepForever!==true;})
      .slice(0,2).forEach(function(v){Drive.Revisions.remove(id,v.id);});
  }catch(e){console.log('TRIAL_SNAPSHOT_CLEANUP_DEFERRED');}
}

// Read-only diagnostic. Does not start a capture or alter the existing trial.
function freezerSnapshotStatus(){
  var p=PropertiesService.getScriptProperties();
  var id=p.getProperty('FREEZER_CALIBRATION_FILE_ID')||'';
  console.log('SNAPSHOT_ENABLED='+(p.getProperty('FREEZER_TRIAL_SNAPSHOT_ENABLED')!=='0'));
  console.log('SNAPSHOT_TARGET_CONFIGURED='+/^[A-Za-z0-9_-]{10,100}$/.test(id));
  console.log('SNAPSHOT_DRIVE_SERVICE_AVAILABLE='+(typeof Drive!=='undefined'));
  if(!/^[A-Za-z0-9_-]{10,100}$/.test(id))return;
  var file=DriveApp.getFileById(id);
  console.log('SNAPSHOT_TARGET_VALID='+(!file.isTrashed()&&file.getMimeType()==='image/jpeg'&&file.getName()==='Freezer-calibration-latest.jpg'&&file.getSharingAccess()===DriveApp.Access.PRIVATE&&!file.getEditors().length&&!file.getViewers().length));
  var b=file.getBlob().getBytes();
  var fp=Utilities.computeDigest(Utilities.DigestAlgorithm.SHA_256,b).map(function(x){return ('0'+(x&255).toString(16)).slice(-2);}).join('').slice(0,16);
  console.log('SNAPSHOT_UPDATED_UTC='+file.getLastUpdated().toISOString()+' fingerprint='+fp);
  var tab=freezerTrialTab_(false);
  var n=tab.getLastRow();
  if(n>1){var row=tab.getRange(n,1,1,5).getValues()[0];console.log('LATEST_LOG_FINGERPRINT_MATCH='+ (row[3]===fp)+' capture='+row[4]);}
}


// Read-only transport diagnostic. Safe during an active trial: no capture,
// no session renewal, no spreadsheet writes and no changes to the lease.
function freezerTransportProbe(){
  var base='https://freezer-monitor-staging.onrender.com';
  var p=PropertiesService.getScriptProperties();
  var token=p.getProperty('FREEZER_STAGING_API_TOKEN');
  var rid=String(Date.now())+'-'+Utilities.getUuid().toLowerCase();
  var jobs=[
    {name:'HEALTH_GET',path:'/health',method:'get',expected:200},
    {name:'RECEIPT_UNAUTH_POST',path:'/v1/camera/integrated-receipt',method:'post',expected:401}
  ];
  if(/^[a-f0-9]{64}$/.test(token||'')){
    jobs.push({name:'RECEIPT_AUTH_POST',path:'/v1/camera/integrated-receipt',method:'post',expected:404,auth:true});
  }else console.log('TRANSPORT_PROBE AUTH_TOKEN_NOT_CONFIGURED');
  jobs.forEach(function(j){
    var began=Date.now();
    var o={method:j.method,followRedirects:false,validateHttpsCertificates:true,muteHttpExceptions:true};
    if(j.method==='post'){o.contentType='application/json';o.payload=JSON.stringify({request_id:rid});}
    if(j.auth)o.headers={Authorization:'Bearer '+token};
    try{
      var r=UrlFetchApp.fetch(base+j.path,o),code=r.getResponseCode();
      var data=null;try{var body=r.getContentText();if(body.length<=2048)data=JSON.parse(body);}catch(e){}
      var status=data&&['STAGING_READY','DEPENDENCY_MISSING','UNAUTHORIZED','REQUEST_UNKNOWN','NOT_FOUND','STAGING_NOT_CONFIGURED'].indexOf(data.status)>=0?data.status:'UNRECOGNIZED';
      console.log('TRANSPORT_PROBE '+j.name+' http='+code+' expected='+j.expected+' status='+status+' elapsed_ms='+(Date.now()-began));
    }catch(e){
      var label=freezerTransportExceptionKind_(e);
      console.log('TRANSPORT_PROBE '+j.name+' error='+label+' elapsed_ms='+(Date.now()-began));
      // For the two unauthenticated probes only, retain the exception in the
      // private execution log, with URL and identifier redaction. No body,
      // headers, token or authenticated error text is logged.
      if(!j.auth){
        var m=String(e&&e.message||e||'').replace(/https?:\/\/[^\s]+/gi,'[URL]').replace(/[A-Za-z0-9_+\/=.-]{24,}/g,'[REDACTED]').replace(/[\r\n\t]/g,' ').slice(0,220);
        console.log('TRANSPORT_PROBE_EXCEPTION '+j.name+' '+m);
      }
    }
  });
}
