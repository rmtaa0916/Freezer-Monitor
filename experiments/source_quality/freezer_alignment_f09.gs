// F09: two saved private frames, no camera acquisition, no trigger changes.
function freezerF09SavedPair_(persist) {
  var lock=LockService.getScriptLock();
  if(!lock.tryLock(10000))throw Error('F09_BUSY');
  try {
    var p=PropertiesService.getScriptProperties(),raw=p.getProperty('FREEZER_PRIVATE_SNAPSHOT_F08_JOURNAL'),
      token=p.getProperty('FREEZER_STAGING_API_TOKEN'),cal=p.getProperty('FREEZER_CALIBRATION_FILE_ID');
    if(!raw||!cal||!/^[a-f0-9]{64}$/.test(token||''))throw Error('F09_CONFIG_REQUIRED');
    var j=JSON.parse(raw);
    if(j.version!==1||j.state!=='COMPLETE'||!/^[a-f0-9]{64}$/.test(j.image_sha256||'')||
       !/^[A-Za-z0-9_-]{10,100}$/.test(j.file_id||''))throw Error('F09_JOURNAL_REQUIRED');
    function bytes(id){
      var f=DriveApp.getFileById(id);
      if(f.isTrashed()||f.getMimeType()!=='image/jpeg'||!freezerPrivateFileF08_(f))throw Error('F09_PRIVATE_JPEG_REQUIRED');
      var b=f.getBlob().getBytes();
      if(b.length<4||b.length>262144)throw Error('F09_SIZE_INVALID');
      return {b:b,hash:freezerPrivateHashF08_(b)};
    }
    var reference=bytes(cal),observation=bytes(j.file_id);
    if(observation.hash!==j.image_sha256||observation.b.length!==j.jpeg_bytes||
       reference.hash===observation.hash)throw Error('F09_EVIDENCE_HASH_INVALID');
    function send(x,extra){
      var body={image_b64:Utilities.base64Encode(x.b),fingerprint:x.hash.slice(0,16)};
      Object.keys(extra).forEach(function(k){body[k]=extra[k];});
      var r=UrlFetchApp.fetch('https://freezer-monitor-staging.onrender.com/v1/camera/alignment-reference',
        {method:'post',contentType:'application/json',headers:{Authorization:'Bearer '+token},
         payload:JSON.stringify(body),followRedirects:false,validateHttpsCertificates:true,muteHttpExceptions:true});
      if(r.getResponseCode()!==200||r.getContentText().length>16000)throw Error('F09_INSPECTION_HTTP_'+r.getResponseCode());
      var d=JSON.parse(r.getContentText());
      if(d.fingerprint!==x.hash.slice(0,16)||d.monitoring_enabled!==false)throw Error('F09_RESPONSE_INVALID');
      return d;
    }
    var e=send(reference,{alignment_profile:'F09'});
    if(e.status!=='ALIGNMENT_REFERENCE_READY'||e.version!==9||
       typeof e.reference!=='string'||!/^F09:[A-Za-z0-9+/]+={0,2}$/.test(e.reference))throw Error('F09_REFERENCE_INVALID');
    var d=send(observation,{alignment_reference:e.reference}),a=d.diagnostics||{},g=a.alignment||{},q=a.recognition||{};
    if(d.status!=='ALIGNMENT_SAMPLE_INSPECTED'||a.reading!==null||a.fresh_frame_verified!==false)throw Error('F09_RESPONSE_INVALID');
    var clock=typeof a.clock_candidate==='string'?Date.parse(a.clock_candidate):NaN;
    var clockOk=Number.isFinite(clock)&&clock>=j.request_started_ms-180000&&clock<=j.frame_decoded_ms+10000;
    var qualified=g.status==='ALIGNMENT_OK'&&g.profile==='F09'&&clockOk&&q.status==='ADVISORY_CANDIDATE'&&
       q.sign_candidate==='NEGATIVE'&&q.validated===false&&q.candidate===80;
    // This is the manually reviewed F08 observation, not a general calibration claim.
    var status={status:qualified?'F09_SAVED_PAIR_PASS':'F09_SAVED_PAIR_UNCERTAIN',
       alignment:g.status||'UNVERIFIED',score:g.score,margin:g.margin,
       clock:a.clock_candidate||null,clock_ok:clockOk,sign:q.sign_candidate||'UNVERIFIED',
       magnitude:q.candidate===undefined?null:q.candidate,reference_persisted:false,
       validated:false,monitoring_enabled:false,capture_attempts:0};
    if(persist){
      if(!qualified)throw Error('F09_SAVED_PAIR_NOT_QUALIFIED');
      if(p.getProperty('FREEZER_PANEL_ALIGNMENT_F09')!==null)throw Error('F09_REFERENCE_ALREADY_ENROLLED');
      p.setProperty('FREEZER_PANEL_ALIGNMENT_F09',e.reference);
      status.reference_persisted=true;
    }
    return status;
  }finally{lock.releaseLock();}
}
function freezerF09EvaluateSavedPair(){return freezerF09SavedPair_(false);}
function freezerF09EnrollSavedPair(){return freezerF09SavedPair_(true);}
