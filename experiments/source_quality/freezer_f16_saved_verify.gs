// F16: one private saved image per request. No camera acquisition, enrollment,
// freshness mutation, scheduler lock, or notification. Existing pinned reference
// and image hash must match. This is an advisory recognizer verification only.
function freezerF16VerifySavedLatest(){
  return freezerF16VerifySavedFrame_('LATEST');
}
function freezerF16VerifySavedReference(){
  return freezerF16VerifySavedFrame_('REFERENCE');
}
function freezerF16VerifySavedFrame_(which){
  if(!freezerManualCaptureOperator_())return {status:'OPERATOR_AUTH_REQUIRED'};
  if(which!=='LATEST'&&which!=='REFERENCE')throw Error('F16_SAMPLE_INVALID');
  var p=PropertiesService.getScriptProperties(),token=p.getProperty('FREEZER_STAGING_API_TOKEN'),
      fallback=p.getProperty('FREEZER_PANEL_ALIGNMENT_F09');
  if(!/^[a-f0-9]{64}$/.test(token||''))throw Error('F16_CONFIGURATION_REQUIRED');
  var reference=freezerF10Reference_(p,fallback),
      j=JSON.parse(p.getProperty('FREEZER_PRIVATE_SNAPSHOT_F08_JOURNAL'));
  // Fixed verified historical evidence only; rolling target may have advanced.
  var expected=which==='REFERENCE'?j.image_sha256:'63188a4be96dea7be47e7d577cf06010bf5903931c370a43524412ec42b0c587';
  var id=which==='REFERENCE'?j.file_id:p.getProperty('FREEZER_CALIBRATION_FILE_ID');
  if(!/^[a-f0-9]{64}$/.test(expected||'')||!/^[A-Za-z0-9_-]{10,100}$/.test(id||''))throw Error('F16_EVIDENCE_REQUIRED');
  var file=DriveApp.getFileById(id);
  if(file.isTrashed()||file.getMimeType()!=='image/jpeg'||!freezerPrivateFileF08_(file))throw Error('F16_SAMPLE_NOT_PRIVATE');
  var b=file.getBlob().getBytes();
  if(b.length<4||b.length>262144||freezerPrivateHashF08_(b)!==expected)
    return {status:'F16_SAMPLE_CHANGED',sample:which,capture_attempts:0};
  var start=Date.now();
  var r=UrlFetchApp.fetch('https://freezer-monitor-staging.onrender.com/v1/camera/alignment-reference',{
    method:'post',contentType:'application/json',headers:{Authorization:'Bearer '+token},
    payload:JSON.stringify({image_b64:Utilities.base64Encode(b),fingerprint:expected.slice(0,16),alignment_reference:reference}),
    followRedirects:false,validateHttpsCertificates:true,muteHttpExceptions:true});
  var elapsed=Date.now()-start;
  if(r.getResponseCode()!==200||r.getContentText().length>16000)
    return {status:'F16_INSPECTION_HTTP_ERROR',http:r.getResponseCode(),elapsed_ms:elapsed,capture_attempts:0};
  var d=JSON.parse(r.getContentText()),a=d.diagnostics||{},g=a.alignment||{},q=a.recognition||{},n=a.native_recognition||{};
  if(d.status!=='ALIGNMENT_SAMPLE_INSPECTED'||d.fingerprint!==expected.slice(0,16)||d.monitoring_enabled!==false||
      a.reading!==null||a.fresh_frame_verified!==false||q.validated===true)throw Error('F16_RESPONSE_INVALID');
  var good=g.status==='ALIGNMENT_OK'&&q.status==='ADVISORY_CANDIDATE'&&q.validated===false&&
      q.sign_candidate==='NEGATIVE'&&Number.isInteger(q.candidate)&&q.candidate>=0&&q.candidate<=99;
  function geometry(v){return v&&v.geometry==='BOUNDED_WIDE_SEGMENTS'?'WIDE':'PRIMARY';}
  return {status:good?'F16_SAVED_CANDIDATE':'F16_SAVED_UNCERTAIN',sample:which,
    fingerprint:d.fingerprint,magnitude:good?q.candidate:null,sign:good?'NEGATIVE':'UNVERIFIED',
    profile:g.profile==='F10'?'F10':g.profile==='F09'?'F09':'UNKNOWN',
    left_geometry:geometry(n.left),right_geometry:geometry(n.right),elapsed_ms:elapsed,
    capture_attempts:0,validated:false};
}
