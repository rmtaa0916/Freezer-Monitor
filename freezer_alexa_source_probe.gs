// Manual diagnostic only; never publishes a reading or fetches a snapshot address.
function freezerAlexaProbePreflight() {
  var p=PropertiesService.getScriptProperties();
  if(p.getProperty('FREEZER_ALEXA_PROBE_CALLER_ENABLED')!=='1') return 'PROBE_CALLER_DISABLED';
  // Any existing property is consumed, including empty or malformed records.
  if(p.getProperty('FREEZER_ALEXA_PROBE_R83_JOURNAL')!==null) return 'PROBE_JOURNAL_EXISTS';
  var s=freezerVaultRead_();
  var did=p.getProperty('FREEZER_EXPECTED_DEVICE_ID'),token=p.getProperty('FREEZER_STAGING_API_TOKEN');
  if(!did || !/^[0-9]{1,24}$/.test(did) || !token || !/^[a-f0-9]{64}$/.test(token) ||
     !s || !Number.isInteger(s.revision) || s.revision<1 || typeof s.envelope!=='string' || !s.envelope)
    throw Error('ALEXA_CONFIGURATION_REQUIRED');
  return 'ALEXA_PREFLIGHT_READY';
}
function freezerAlexaValidateResult_(d, revision) {
  if(!d || d.monitoring_enabled!==false || d.fresh_frame_verified!==false || d.usable_capture_verified!==false ||
     (d.status!=='PROBE_DISABLED' && d.revision!==revision)) throw Error('ALEXA_PROBE_BAD_RESPONSE');
  var statuses=['PROBE_DISABLED','CAPTURE_BUSY','PROBE_ALREADY_ATTEMPTED','PROBE_LIMIT',
    'PROBE_OUTCOME_UNCERTAIN','RESPONSE_CLASSIFIED','EXPECTED_DEVICE_INVALID','RESPONSE_INVALID',
    'ACTION_REJECTED','TARGET_IDENTITY_MISMATCH','ACTION_ID_MISMATCH','RESPONSE_SHAPE_REVIEW_REQUIRED',
    'EXPIRATION_INVALID','HOST_ALLOWLIST_INVALID','TARGET_OFFLINE'];
  if(statuses.indexOf(d.status)<0) throw Error('ALEXA_PROBE_BAD_RESPONSE');
  var result={status:d.status,usable_capture_verified:false,fresh_frame_verified:false,monitoring_enabled:false};
  if(d.status==='RESPONSE_CLASSIFIED'){
    var common=['ABSENT','INVALID','HOST_NOT_ALLOWLISTED','AUTH_IN_URL_REVIEW_REQUIRED'];
    var streams=common.concat(['RTSP_ADDRESS_PRESENT','RTSPS_ADDRESS_PRESENT']);
    var snapshots=common.concat(['HTTPS_ADDRESS_PRESENT','HTTP_ADDRESS_PRESENT_REVIEW_REQUIRED']);
    if(streams.indexOf(d.stream)<0 || snapshots.indexOf(d.snapshot)<0 ||
       !Number.isInteger(d.expiration_seconds) || d.expiration_seconds<1 || d.expiration_seconds>3600)
      throw Error('ALEXA_PROBE_BAD_RESPONSE');
    result.stream=d.stream;result.snapshot=d.snapshot;result.expiration_seconds=d.expiration_seconds;
  }
  return result;
}
function freezerRunAlexaSourceProbe() {
  var lock=LockService.getScriptLock();
  if(!lock.tryLock(10000)) throw Error('ALEXA_PROBE_BUSY');
  try {
    var preflight=freezerAlexaProbePreflight();
    if(preflight!=='ALEXA_PREFLIGHT_READY') throw Error(preflight);
    var p=PropertiesService.getScriptProperties(),s=freezerVaultRead_();
    var journal='FREEZER_ALEXA_PROBE_R83_JOURNAL';
    var request={revision:s.revision,envelope:s.envelope,expected_device_id:p.getProperty('FREEZER_EXPECTED_DEVICE_ID')};
    var reservation=JSON.stringify({state:'DISPATCHED',revision:s.revision,at:Date.now()});
    p.setProperty(journal,reservation);
    if(p.getProperty(journal)!==reservation) throw Error('PROBE_RESERVATION_UNCONFIRMED');
    var r;
    try {
      r=UrlFetchApp.fetch('https://freezer-monitor-staging.onrender.com/v1/camera/alexa-probe',{
        method:'post',contentType:'application/json',
        headers:{Authorization:'Bearer '+p.getProperty('FREEZER_STAGING_API_TOKEN')},
        payload:JSON.stringify(request),followRedirects:false,validateHttpsCertificates:true,muteHttpExceptions:true
      });
    } catch(e) {throw Error('ALEXA_PROBE_OUTCOME_UNCERTAIN');}
    if(r.getResponseCode()!==200) throw Error('ALEXA_PROBE_HTTP_'+r.getResponseCode());
    var raw=r.getContentText(),d;
    if(raw.length>4096) throw Error('ALEXA_PROBE_BAD_RESPONSE');
    try{d=JSON.parse(raw);}catch(e){throw Error('ALEXA_PROBE_BAD_RESPONSE');}
    var result=freezerAlexaValidateResult_(d,s.revision);
    p.setProperty(journal,JSON.stringify({state:'RECEIVED',revision:s.revision,at:Date.now(),result:result}));
    console.log('ALEXA_PROBE_RESULT '+JSON.stringify(result));
    return result;
  } finally {lock.releaseLock();}
}
