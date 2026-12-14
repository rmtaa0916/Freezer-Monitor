// F08: one private evidence capture. No triggers, accepted reading or alerts.
function freezerPrivateSnapshotF08(){return freezerPrivateSnapshotRunF08_(false);}
function freezerPrivateSnapshotReceiptF08(){return freezerPrivateSnapshotRunF08_(true);}
function freezerPrivateSnapshotPreflightF08(){
  var raw=PropertiesService.getScriptProperties().getProperty('FREEZER_PRIVATE_SNAPSHOT_F08_JOURNAL');
  if(raw===null)return {journal:'ABSENT'};
  try{
    var j=JSON.parse(raw);
    return {journal:j.version===1&&['DISPATCHED','PUBLISH_STARTED','COMPLETE','COMPLETE_NO_IMAGE'].indexOf(j.state)>=0?j.state:'INVALID'};
  }catch(e){return {journal:'INVALID'};}
}
function freezerPrivateSnapshotRunF08_(lookup){
  var lock=LockService.getScriptLock();
  if(!lock.tryLock(10000))throw Error('PRIVATE_SNAPSHOT_BUSY');
  try{
    var p=PropertiesService.getScriptProperties(),key='FREEZER_PRIVATE_SNAPSHOT_F08_JOURNAL',
      old=p.getProperty(key),token=p.getProperty('FREEZER_STAGING_API_TOKEN'),did=p.getProperty('FREEZER_EXPECTED_DEVICE_ID'),j,s;
    if(!/^[a-f0-9]{64}$/.test(token||'')||!/^[0-9]{1,24}$/.test(did||''))throw Error('PRIVATE_SNAPSHOT_CONFIG_REQUIRED');
    if(lookup){
      if(old===null)throw Error('PRIVATE_SNAPSHOT_JOURNAL_MISSING');
      j=JSON.parse(old);
      if(j.version!==1||j.profile!==2||j.state!=='DISPATCHED'||!Number.isInteger(j.revision)||j.revision<1||
        !/^\d{13}-[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/.test(j.request_id||''))
        throw Error('PRIVATE_SNAPSHOT_LOOKUP_NOT_ADMITTED');
    }else{
      if(old!==null)throw Error('PRIVATE_SNAPSHOT_ALREADY_STARTED');
      // The completed F07 journal is immutable; F08 is a separately authorized diagnostic.
      var prior;
      try{prior=JSON.parse(p.getProperty('FREEZER_PRIVATE_SNAPSHOT_F07_JOURNAL'));}catch(e){throw Error('F08_PRIOR_JOURNAL_UNVERIFIED');}
      if(!prior||prior.version!==1||prior.state!=='COMPLETE_NO_IMAGE')throw Error('F08_PRIOR_JOURNAL_UNVERIFIED');
      s=freezerVaultRead_();
      if(!Number.isInteger(s.revision)||s.revision<1||typeof s.envelope!=='string')throw Error('PRIVATE_SNAPSHOT_VAULT_REQUIRED');
      j={version:1,profile:2,revision:s.revision,state:'DISPATCHED',request_id:String(Date.now())+'-'+Utilities.getUuid().toLowerCase()};
      p.setProperty(key,JSON.stringify(j));
    }
    var body=lookup?{request_id:j.request_id}:{revision:s.revision,envelope:s.envelope,expected_device_id:did,
      video_attribute:2,intent:'compare-hls-transport',include_snapshot:true};
    var headers={Authorization:'Bearer '+token};
    if(!lookup)headers['X-Freezer-Request-Id']=j.request_id;
    var response;
    try{
      response=UrlFetchApp.fetch('https://freezer-monitor-staging.onrender.com/v1/camera/'+(lookup?'hls-transport-receipt':'hls-transport-diagnostic'),
        {method:'post',contentType:'application/json',headers:headers,payload:JSON.stringify(body),followRedirects:false,validateHttpsCertificates:true,muteHttpExceptions:true});
    }catch(e){throw Error('PRIVATE_SNAPSHOT_NETWORK_UNCERTAIN_USE_RECEIPT');}
    if(response.getResponseCode()!==200)throw Error('PRIVATE_SNAPSHOT_HTTP_'+response.getResponseCode()+'_USE_RECEIPT');
    var raw=response.getContentText(),d;
    if(raw.length>400000)throw Error('PRIVATE_SNAPSHOT_RESPONSE_LIMIT');
    try{d=JSON.parse(raw);}catch(e){throw Error('PRIVATE_SNAPSHOT_RESPONSE_INVALID');}
    var evidence=freezerHlsTransportValidateF06_(d,j);
    j.transport_classification=evidence.transport_classification;
    if(d.snapshot_status!=='PRIVATE_SNAPSHOT_READY'){
      if(['SNAPSHOT_REJECTED','SNAPSHOT_UNAVAILABLE'].indexOf(d.snapshot_status)<0||
         Object.prototype.hasOwnProperty.call(d,'image_b64'))throw Error('PRIVATE_SNAPSHOT_RESPONSE_INVALID');
      j.state='COMPLETE_NO_IMAGE';j.snapshot_status=d.snapshot_status;
      p.setProperty(key,JSON.stringify(j));
      return {state:j.state,request_id:j.request_id,snapshot_status:j.snapshot_status,fresh_frame_verified:false,validated:false};
    }
    var b=freezerPrivateSnapshotBytesF08_(d,j,Date.now());
    j.state='PUBLISH_STARTED';p.setProperty(key,JSON.stringify(j));
    var file=DriveApp.createFile(Utilities.newBlob(b,'image/jpeg','Coldwatch-F08-'+j.request_id+'.jpg'));
    if(!freezerPrivateFileF08_(file)){
      file.setTrashed(true);throw Error('PRIVATE_SNAPSHOT_FILE_NOT_PRIVATE');
    }
    j.state='COMPLETE';j.file_id=file.getId();j.image_sha256=d.image_sha256;j.fingerprint=d.fingerprint;
    j.dimensions={width:d.observed_dimensions.width,height:d.observed_dimensions.height};
    j.request_started_ms=d.request_started_ms;j.frame_decoded_ms=d.frame_decoded_ms;j.jpeg_bytes=d.jpeg_bytes;
    p.setProperty(key,JSON.stringify(j));
    return {state:j.state,request_id:j.request_id,file_id:j.file_id,image_sha256:j.image_sha256,
      dimensions:j.dimensions,request_started_ms:j.request_started_ms,frame_decoded_ms:j.frame_decoded_ms,
      fresh_frame_verified:false,validated:false,reading:null};
  }finally{lock.releaseLock();}
}
function freezerPrivateHashF08_(b){
  return Utilities.computeDigest(Utilities.DigestAlgorithm.SHA_256,b).map(function(x){return ('0'+(x&255).toString(16)).slice(-2);}).join('');
}
function freezerPrivateFileF08_(file){
  return file.getSharingAccess()===DriveApp.Access.PRIVATE&&file.getEditors().length===0&&file.getViewers().length===0;
}
function freezerPrivateSnapshotBytesF08_(d,j,received){
  var size=d.observed_dimensions,stamp=Number(j.request_id.slice(0,13));
  if(d.status!=='HLS_TRANSPORT_DIAGNOSTIC_COMPLETE'||d.https_status!==200||d.playlist_valid!==true||
     d.ffmpeg_status!=='JPEG_DECODED'||d.jpeg_valid!==true||d.stream_cleanup_status!=='STOP_CONFIRMED'||
     !size||!Number.isInteger(size.width)||!Number.isInteger(size.height)||
     ['640x360','1280x720','1920x1080'].indexOf(size.width+'x'+size.height)<0||
     !Number.isSafeInteger(d.request_started_ms)||!Number.isSafeInteger(d.frame_decoded_ms)||
     d.request_started_ms<stamp-10000||d.frame_decoded_ms<d.request_started_ms||
     d.frame_decoded_ms-d.request_started_ms>120000||d.frame_decoded_ms>received+10000||
     !/^[a-f0-9]{64}$/.test(d.image_sha256||'')||d.fingerprint!==d.image_sha256.slice(0,16)||
     !Number.isInteger(d.jpeg_bytes)||d.jpeg_bytes<4||d.jpeg_bytes>262144||
     typeof d.image_b64!=='string'||d.image_b64.length>349528||!/^[A-Za-z0-9+/]+={0,2}$/.test(d.image_b64))
    throw Error('PRIVATE_SNAPSHOT_RESPONSE_INVALID');
  var b=Utilities.base64Decode(d.image_b64);
  if(b.length!==d.jpeg_bytes||(b[0]&255)!==255||(b[1]&255)!==216||
     (b[b.length-2]&255)!==255||(b[b.length-1]&255)!==217||
     freezerPrivateHashF08_(b)!==d.image_sha256)throw Error('PRIVATE_SNAPSHOT_HASH_OR_JPEG_INVALID');
  return b;
}
// Read and analyze the saved frame only. No stream acquisition, new reference,
// alert, state update, or accepted temperature. Human review remains required.
function freezerPrivateSnapshotInspectF08(){
  var p=PropertiesService.getScriptProperties(),raw=p.getProperty('FREEZER_PRIVATE_SNAPSHOT_F08_JOURNAL'),
    token=p.getProperty('FREEZER_STAGING_API_TOKEN'),ref=p.getProperty('FREEZER_PANEL_ALIGNMENT_V1');
  if(!raw||!/^[a-f0-9]{64}$/.test(token||'')||!ref)throw Error('PRIVATE_INSPECTION_CONFIG_REQUIRED');
  var j=JSON.parse(raw);
  if(j.version!==1||j.state!=='COMPLETE'||!/^[A-Za-z0-9_-]{10,100}$/.test(j.file_id||'')||
     !/^[a-f0-9]{64}$/.test(j.image_sha256||'')||j.fingerprint!==j.image_sha256.slice(0,16)||
     !Number.isSafeInteger(j.request_started_ms)||!Number.isSafeInteger(j.frame_decoded_ms)||
     j.frame_decoded_ms<j.request_started_ms||j.frame_decoded_ms-j.request_started_ms>120000)
    throw Error('PRIVATE_INSPECTION_JOURNAL_INVALID');
  var f=DriveApp.getFileById(j.file_id);
  if(!freezerPrivateFileF08_(f))throw Error('PRIVATE_INSPECTION_FILE_NOT_PRIVATE');
  var bytes=f.getBlob().getBytes();
  if(bytes.length!==j.jpeg_bytes||bytes.length>262144||freezerPrivateHashF08_(bytes)!==j.image_sha256)
    throw Error('PRIVATE_INSPECTION_HASH_MISMATCH');
  var response=UrlFetchApp.fetch('https://freezer-monitor-staging.onrender.com/v1/camera/alignment-reference',{
    method:'post',contentType:'application/json',headers:{Authorization:'Bearer '+token},
    payload:JSON.stringify({image_b64:Utilities.base64Encode(bytes),fingerprint:j.fingerprint,alignment_reference:ref}),
    followRedirects:false,validateHttpsCertificates:true,muteHttpExceptions:true});
  if(response.getResponseCode()!==200)throw Error('PRIVATE_INSPECTION_HTTP_'+response.getResponseCode());
  var text=response.getContentText();
  if(text.length>16000)throw Error('PRIVATE_INSPECTION_RESPONSE_LIMIT');
  var d=JSON.parse(text);
  if(d.status!=='ALIGNMENT_SAMPLE_INSPECTED'||d.fingerprint!==j.fingerprint||d.monitoring_enabled!==false)
    throw Error('PRIVATE_INSPECTION_RESPONSE_INVALID');
  var a=d.diagnostics||{},g=a.alignment||{},q=a.recognition||{},clock=a.clock_candidate,clockMs=null;
  if(typeof clock==='string'&&/^\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d\+08:00$/.test(clock)){
    var parsed=Date.parse(clock);
    if(Number.isFinite(parsed))clockMs=parsed;
  }
  var clockStatus='CLOCK_UNREADABLE_OR_INVALID';
  if(clockMs!==null){
    clockStatus=clockMs>j.frame_decoded_ms+10000?'CLOCK_IN_FUTURE':
      clockMs<j.request_started_ms-180000||j.frame_decoded_ms-clockMs>180000?'CLOCK_STALE':'CLOCK_AGE_CANDIDATE_OK';
  }
  var aligned=g.status==='ALIGNMENT_OK',candidate=aligned&&q.status==='ADVISORY_CANDIDATE'&&q.validated===false&&
     Number.isInteger(q.candidate)&&q.candidate>=0&&q.candidate<=99?q.candidate:null;
  return {status:'SAVED_FRAME_INSPECTED',file_id:j.file_id,image_sha256:j.image_sha256,
    alignment_status:aligned?'ALIGNMENT_OK':'ALIGNMENT_UNVERIFIED',clock_candidate:clockMs===null?null:clock,
    clock_status:clockStatus,clock_age_seconds:clockMs===null?null:Math.round((j.frame_decoded_ms-clockMs)/1000),
    temperature_magnitude_candidate:candidate,reading:null,validated:false,fresh_frame_verified:false,
    human_review_required:true,monitoring_enabled:false};
}
