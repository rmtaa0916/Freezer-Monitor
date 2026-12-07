// Manual advisory-only end-to-end experiment.
// Requires existing session store and panel-alignment enrollment.
// No Drive write, Sheet write, alerts, trigger, token refresh, or accepted temperature.
function freezerRunIntegratedCheck() {
  var lock=LockService.getScriptLock();
  if(!lock.tryLock(10000))throw Error('MONITOR_BUSY');
  try {
    var p=PropertiesService.getScriptProperties(),s=freezerVaultRead_();
    var token=p.getProperty('FREEZER_STAGING_API_TOKEN');
    var did=p.getProperty('FREEZER_EXPECTED_DEVICE_ID');
    var ref=p.getProperty('FREEZER_PANEL_ALIGNMENT_V1');
    var previous=p.getProperty('FREEZER_ADVISORY_CLOCK_V1');
    if(!token||! /^[a-f0-9]{64}$/.test(token)||!did||! /^[0-9]{1,24}$/.test(did)||s.revision<1||!ref)
      throw Error('INTEGRATED_CONFIGURATION_REQUIRED');
    var r;
    try {
      r=UrlFetchApp.fetch('https://freezer-monitor-staging.onrender.com/v1/camera/integrated-check',{
        method:'post',contentType:'application/json',headers:{Authorization:'Bearer '+token},
        payload:JSON.stringify({revision:s.revision,envelope:s.envelope,expected_device_id:did,
          alignment_reference:ref,previous_clock:previous||null}),
        followRedirects:false,validateHttpsCertificates:true,muteHttpExceptions:true
      });
    }catch(e){throw Error('INTEGRATED_NETWORK_ERROR');}
    if(r.getResponseCode()!==200)throw Error('INTEGRATED_HTTP_'+r.getResponseCode());
    var raw=r.getContentText(),d;
    if(raw.length>16000)throw Error('INTEGRATED_RESPONSE_LIMIT');
    try{d=JSON.parse(raw);}catch(e){throw Error('INTEGRATED_BAD_RESPONSE');}
    if(d.revision!==s.revision||d.monitoring_enabled!==false||d.fresh_frame_verified!==false||
       Object.prototype.hasOwnProperty.call(d,'image_b64'))throw Error('INTEGRATED_BAD_RESPONSE');
    var ses=d.session;
    if(ses&&['SESSION_NOT_DUE','RENEWAL_DUE','SESSION_EXPIRED'].indexOf(ses.status)>=0&&
        ses.renewal_performed===false&&Number.isFinite(ses.expires_in_seconds)&&Number.isFinite(ses.renewal_due_in_seconds))
      console.log('SESSION '+ses.status+' expires_in_seconds='+ses.expires_in_seconds+' renewal_due_in_seconds='+ses.renewal_due_in_seconds);
    else console.log('SESSION_STATUS_UNAVAILABLE');
    if(d.status!=='INTEGRATED_CHECK_COMPLETE') {
      var allowed=['CAPTURE_BUSY','TARGET_IDENTITY_MISMATCH','TARGET_OFFLINE','STREAM_ACTION_REJECTED','NO_HLS_ADDRESS',
        'NO_UNIQUE_HLS_ADDRESS','FRAME_DECODE_FAILED','CAPTURE_FAILED','SESSION_EXPIRED','SESSION_STATUS_UNAVAILABLE'];
      console.log('INTEGRATED_CHECK_INCOMPLETE '+(allowed.indexOf(d.status)>=0?d.status:'UNSPECIFIED'));
      return;
    }
    if(d.purpose!=='advisory_only')throw Error('INTEGRATED_BAD_RESPONSE');
    var a=d.diagnostics||{},t=a.alignment||{},q=a.recognition||{},f=d.freshness||{};
    if(['ALIGNMENT_OK','ALIGNMENT_FAILED'].indexOf(t.status)>=0&&[t.dx,t.dy,t.scale,t.angle,t.score,t.margin].every(Number.isFinite))
      console.log(t.status+' dx='+t.dx+' dy='+t.dy+' scale='+t.scale+' angle='+t.angle+' score='+t.score+' margin='+t.margin);
    else console.log('ALIGNMENT_UNVERIFIED');
    var clock=typeof a.clock_candidate==='string'&&/^\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d\+08:00$/.test(a.clock_candidate)?a.clock_candidate:null;
    var clockStatuses=['CLOCK_AGE_CANDIDATE_OK','CLOCK_STALE','CLOCK_NOT_ADVANCING','CLOCK_IN_FUTURE','CLOCK_UNREADABLE_OR_INVALID'];
    console.log('CLOCK '+(clockStatuses.indexOf(f.status)>=0?f.status:'UNVERIFIED')+' timestamp='+(clock||'UNREADABLE')+
      ' age_seconds='+(Number.isFinite(f.age_seconds)?f.age_seconds:'UNKNOWN'));
    if(t.status==='ALIGNMENT_OK'&&q.validated===false) {
      var format=function(x) {
        return x&&Number.isInteger(x.hypothesis)&&x.hypothesis>=0&&x.hypothesis<=9&&Number.isFinite(x.fit_error)&&Number.isFinite(x.margin)
          ? x.hypothesis+' fit='+x.fit_error+' margin='+x.margin:'UNREADABLE';
      };
      console.log('DIGITS left='+format(q.left)+' right='+format(q.right));
      if(q.status==='ADVISORY_CANDIDATE'&&Number.isInteger(q.candidate)&&q.candidate>=0&&q.candidate<=99)
        console.log('TEMPERATURE_ADVISORY_CANDIDATE '+q.candidate+' validated=false');
      else console.log('TEMPERATURE_UNCERTAIN');
    } else console.log('TEMPERATURE_UNCERTAIN');
    // Track advancing OCR hypotheses solely for replay testing, not accepted observations.
    if(clock&&f.status==='CLOCK_AGE_CANDIDATE_OK'&&f.verified===false&&(!previous||Date.parse(clock)>Date.parse(previous)))
      p.setProperty('FREEZER_ADVISORY_CLOCK_V1',clock);
    console.log('INTEGRATED_CHECK_COMPLETE monitoring=DISABLED');
  }finally{lock.releaseLock();}
}
