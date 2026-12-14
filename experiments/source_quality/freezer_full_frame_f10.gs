// Full-frame reference, bound to the existing private F08 JPEG.
// No new acquisition, no reference overwrite, no public sharing.
function freezerF10Reference_(p,fallback){
  if(typeof fallback!=='string'||!/^F09:[A-Za-z0-9+/]+={0,2}$/.test(fallback))throw Error('F10_FALLBACK_REQUIRED');
  var raw=p.getProperty('FREEZER_PRIVATE_SNAPSHOT_F08_JOURNAL');
  if(!raw)throw Error('F10_JOURNAL_REQUIRED');
  var j=JSON.parse(raw);
  if(j.version!==1||j.state!=='COMPLETE'||!/^[a-f0-9]{64}$/.test(j.image_sha256||'')||
     !/^[A-Za-z0-9_-]{10,100}$/.test(j.file_id||''))throw Error('F10_JOURNAL_INVALID');
  var file=DriveApp.getFileById(j.file_id);
  if(file.isTrashed()||file.getMimeType()!=='image/jpeg'||!freezerPrivateFileF08_(file))throw Error('F10_REFERENCE_NOT_PRIVATE');
  var b=file.getBlob().getBytes();
  if(b.length<4||b.length>32768||b.length!==j.jpeg_bytes||freezerPrivateHashF08_(b)!==j.image_sha256)
    throw Error('F10_REFERENCE_HASH_MISMATCH');
  return 'F10:'+j.image_sha256+':'+Utilities.base64Encode(b)+':'+fallback.slice(4);
}


// Reuse the authenticated alignment endpoint. Saved samples only: no capture,
// clock-state mutation, enrollment, file writes, or trigger changes.
function freezerF10EvaluateSavedPair(){
  var lock=LockService.getScriptLock();
  if(!lock.tryLock(10000))throw Error('F10_BUSY');
  try{
    var p=PropertiesService.getScriptProperties(),fallback=p.getProperty('FREEZER_PANEL_ALIGNMENT_F09'),
        token=p.getProperty('FREEZER_STAGING_API_TOKEN'),cal=p.getProperty('FREEZER_CALIBRATION_FILE_ID');
    if(!/^[a-f0-9]{64}$/.test(token||'')||!cal)throw Error('F10_CONFIG_REQUIRED');
    var reference=freezerF10Reference_(p,fallback),j=JSON.parse(p.getProperty('FREEZER_PRIVATE_SNAPSHOT_F08_JOURNAL'));
    function inspect(id,expectedHash){
      var f=DriveApp.getFileById(id);
      if(f.isTrashed()||f.getMimeType()!=='image/jpeg'||!freezerPrivateFileF08_(f))throw Error('F10_SAMPLE_NOT_PRIVATE');
      var b=f.getBlob().getBytes();
      if(b.length<4||b.length>262144)throw Error('F10_SAMPLE_SIZE');
      var hash=freezerPrivateHashF08_(b);
      if(expectedHash&&hash!==expectedHash)throw Error('F10_SAMPLE_HASH_MISMATCH');
      var r=UrlFetchApp.fetch('https://freezer-monitor-staging.onrender.com/v1/camera/alignment-reference',
        {method:'post',contentType:'application/json',headers:{Authorization:'Bearer '+token},
         payload:JSON.stringify({image_b64:Utilities.base64Encode(b),fingerprint:hash.slice(0,16),alignment_reference:reference}),
         followRedirects:false,validateHttpsCertificates:true,muteHttpExceptions:true});
      if(r.getResponseCode()!==200||r.getContentText().length>16000)throw Error('F10_INSPECTION_HTTP_'+r.getResponseCode());
      var d=JSON.parse(r.getContentText()),a=d.diagnostics||{},g=a.alignment||{},q=a.recognition||{},h=a.full_frame_alignment||{};
      if(d.status!=='ALIGNMENT_SAMPLE_INSPECTED'||d.fingerprint!==hash.slice(0,16)||d.monitoring_enabled!==false||
         a.reading!==null||a.fresh_frame_verified!==false||q.validated===true)throw Error('F10_INSPECTION_INVALID');
      var pass=g.status==='ALIGNMENT_OK'&&q.status==='ADVISORY_CANDIDATE'&&q.validated===false&&
        q.sign_candidate==='NEGATIVE'&&Number.isInteger(q.candidate)&&q.candidate>=0&&q.candidate<=99;
      return {same_reference:hash===j.image_sha256,alignment:g.status==='ALIGNMENT_OK'?'ALIGNMENT_OK':'UNVERIFIED',
        profile:g.profile==='F10'?'F10':g.profile==='F09'?'F09':'UNVERIFIED',
        score:Number.isFinite(g.score)?g.score:null,margin:Number.isFinite(g.margin)?g.margin:null,
        displacement_px:Number.isFinite(g.displacement_px)?g.displacement_px:null,
        full_frame_reason:typeof h.reason==='string'&&/^[A-Z_]{1,64}$/.test(h.reason)?h.reason:null,
        magnitude:pass?q.candidate:null,sign:pass?'NEGATIVE':'UNVERIFIED',
        clock:typeof a.clock_candidate==='string'&&/^\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d\+08:00$/.test(a.clock_candidate)?a.clock_candidate:null,
        advisory_candidate:pass};
    }
    var original=inspect(j.file_id,j.image_sha256),independent=inspect(cal,null);
    var clock=Date.parse(original.clock||''),clockOk=Number.isFinite(clock)&&clock>=j.request_started_ms-180000&&clock<=j.frame_decoded_ms+10000;
    var ok=original.profile==='F10'&&original.advisory_candidate&&original.magnitude===80&&clockOk;
    return {status:ok?'F10_SAVED_REFERENCE_PASS':'F10_SAVED_REFERENCE_UNCERTAIN',original:original,
      independent:independent,original_clock_ok:clockOk,capture_attempts:0,validated:false,monitoring_enabled:false};
  }finally{lock.releaseLock();}
}


// Operator preparation only. No camera capture, no trigger creation or email.
// An independent-view failure is reported, never interpreted as a passed reading.
function freezerF10PrepareLiveValidation(){
  var result=freezerF10EvaluateSavedPair();
  if(result.status!=='F10_SAVED_REFERENCE_PASS'||result.original_clock_ok!==true||
      result.original.profile!=='F10'||result.original.advisory_candidate!==true||
      result.original.magnitude!==80||result.original.sign!=='NEGATIVE'||
      result.capture_attempts!==0||result.validated!==false)throw Error('F10_SAVED_GATE_REQUIRED');
  var lock=LockService.getScriptLock();
  if(!lock.tryLock(10000))throw Error('F10_BUSY');
  try{
    var p=PropertiesService.getScriptProperties();
    if(freezerReadTrialControl_(p)||ScriptApp.getProjectTriggers().some(function(t){
      return t.getHandlerFunction()==='freezerScheduledTrialTick';
    }))throw Error('F10_TRIAL_MUST_BE_INACTIVE');
    if(p.getProperty('FREEZER_RENEWAL_INTENT_V1'))throw Error('RENEWAL_REVIEW_REQUIRED');
    freezerF10Reference_(p,p.getProperty('FREEZER_PANEL_ALIGNMENT_F09'));
    p.setProperties({FREEZER_F09_ADVISORY_ENABLED:'1',FREEZER_F10_ADVISORY_ENABLED:'1'});
    return {status:'F10_MANUAL_VALIDATION_READY',independent_candidate:result.independent.advisory_candidate===true,
      capture_attempts:0,monitoring_enabled:false,validated:false};
  }finally{lock.releaseLock();}
}
