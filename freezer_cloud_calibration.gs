// Manual capture overwrites ONE existing private JPEG using the advanced Drive service.
// Keep project and Drive permissions restricted. No triggers or temperature readings.
function freezerCaptureCalibrationSample() {
  var lock=LockService.getScriptLock();
  if (!lock.tryLock(10000)) throw Error('CALIBRATION_BUSY');
  try {
    var p=PropertiesService.getScriptProperties(),s=freezerVaultRead_();
    var did=p.getProperty('FREEZER_EXPECTED_DEVICE_ID'),token=p.getProperty('FREEZER_STAGING_API_TOKEN');
    if (!did || !/^[0-9]{1,24}$/.test(did) || !token || !/^[a-f0-9]{64}$/.test(token) || s.revision<1)
      throw Error('CALIBRATION_CONFIGURATION_REQUIRED');
    var fileId=p.getProperty('FREEZER_CALIBRATION_FILE_ID');
    if (!fileId || !/^[A-Za-z0-9_-]{10,100}$/.test(fileId)) throw Error('CALIBRATION_FILE_ID_REQUIRED');
    if (typeof Drive==='undefined') throw Error('ENABLE_ADVANCED_DRIVE_SERVICE');
    var file=DriveApp.getFileById(fileId);
    if(file.isTrashed() || file.getName()!=='Freezer-calibration-latest.jpg' ||
       file.getMimeType()!=='image/jpeg' || file.getSharingAccess()!==DriveApp.Access.PRIVATE ||
       file.getEditors().length!==0 || file.getViewers().length!==0)
      throw Error('CALIBRATION_TARGET_NOT_PRIVATE_JPEG');
    var reference=p.getProperty('FREEZER_PANEL_ALIGNMENT_V1');
    var request={revision:s.revision,envelope:s.envelope,expected_device_id:did};
    if(reference)request.alignment_reference=reference;
    var r;
    try {
      r=UrlFetchApp.fetch('https://freezer-monitor-staging.onrender.com/v1/camera/calibration',{
        method:'post',contentType:'application/json',headers:{Authorization:'Bearer '+token},
        payload:JSON.stringify(request),
        followRedirects:false,validateHttpsCertificates:true,muteHttpExceptions:true
      });
    } catch(e) {throw Error('CALIBRATION_NETWORK_ERROR');}
    if(r.getResponseCode()!==200) throw Error('CALIBRATION_HTTP_'+r.getResponseCode());
    var raw=r.getContentText(),d;
    if(raw.length>1400000) throw Error('CALIBRATION_RESPONSE_LIMIT');
    try{d=JSON.parse(raw);}catch(e){throw Error('CALIBRATION_BAD_RESPONSE');}
    if(d.revision!==s.revision || d.monitoring_enabled!==false || d.fresh_frame_verified!==false)
      throw Error('CALIBRATION_BAD_RESPONSE');
    if(d.status!=='CALIBRATION_SAMPLE_READY') {
      var safe=['CAPTURE_BUSY','TARGET_IDENTITY_MISMATCH','TARGET_OFFLINE','STREAM_ACTION_REJECTED','NO_HLS_ADDRESS','NO_UNIQUE_HLS_ADDRESS','FRAME_DECODE_FAILED','CAPTURE_FAILED'];
      if(safe.indexOf(d.status)<0)throw Error('CALIBRATION_BAD_RESPONSE');
      throw Error(d.status);
    }
    if(d.purpose!=='manual_calibration_only'||typeof d.image_b64!=='string'|| !/^[A-Za-z0-9+/]+={0,2}$/.test(d.image_b64)||
       !Number.isInteger(d.jpeg_bytes)||d.jpeg_bytes<4||d.jpeg_bytes>1000000)
      throw Error('CALIBRATION_BAD_RESPONSE');
    var b=Utilities.base64Decode(d.image_b64);
    if(b.length!==d.jpeg_bytes || (b[0]&255)!==255 || (b[1]&255)!==216 ||
       (b[b.length-2]&255)!==255 || (b[b.length-1]&255)!==217) throw Error('CALIBRATION_INVALID_JPEG');
    var fp=Utilities.computeDigest(Utilities.DigestAlgorithm.SHA_256,b).map(function(x){return ('0'+(x&255).toString(16)).slice(-2);}).join('').slice(0,16);
    if(fp!==d.fingerprint)throw Error('CALIBRATION_HASH_MISMATCH');
    // Update bytes in place. No fallback that could create an extra file.
    var blob=Utilities.newBlob(b,'image/jpeg','Freezer-calibration-latest.jpg');
    var updated;
    try{
      updated=Drive.Files.update({},fileId,blob,{fields:'id,size,headRevisionId,sha256Checksum',keepRevisionForever:false});
    }catch(e){throw Error('CALIBRATION_FILE_UPDATE_FAILED');}
    var fullHash=Utilities.computeDigest(Utilities.DigestAlgorithm.SHA_256,b).map(function(x){return ('0'+(x&255).toString(16)).slice(-2);}).join('');
    if(updated.id!==fileId || Number(updated.size)!==b.length || updated.sha256Checksum!==fullHash ||
       typeof updated.headRevisionId!=='string')throw Error('CALIBRATION_UPDATE_UNVERIFIED');
    // Remove only obsolete, unpinned binary revisions of this dedicated sample.
    // Never remove the current revision, a pinned revision, or another file.
    var obsolete=[], pageToken;
    try{
      do {
        var opts={fields:'nextPageToken,revisions(id,keepForever)',pageSize:100};
        if(pageToken)opts.pageToken=pageToken;
        var page=Drive.Revisions.list(fileId,opts);
        (page.revisions||[]).forEach(function(v){if(v.id!==updated.headRevisionId&&v.keepForever!==true)obsolete.push(v.id);});
        pageToken=page.nextPageToken;
      }while(pageToken);
      obsolete.forEach(function(rev){Drive.Revisions.remove(fileId,rev);});
    }catch(e){
      console.log('CALIBRATION_REVISION_CLEANUP_INCOMPLETE');
    }
    freezerLogDisplayDiagnostics_(d.diagnostics);
    console.log('CALIBRATION_SAMPLE_REPLACED '+file.getUrl()+' fingerprint='+fp+' freshness=UNVERIFIED');
  }finally{lock.releaseLock();}
}

// Explicit enrollment from the existing, visually confirmed reference JPEG.
// Stores only a compact sparse reference in private Script Properties.
// Never silently replaces an enrolled reference or creates a Drive file.
function freezerInitializePanelAlignment() {
  var lock=LockService.getScriptLock();
  if(!lock.tryLock(10000))throw Error('CALIBRATION_BUSY');
  try {
    var p=PropertiesService.getScriptProperties();
    if(p.getProperty('FREEZER_PANEL_ALIGNMENT_V1'))throw Error('ALIGNMENT_REFERENCE_ALREADY_ENROLLED');
    var fileId=p.getProperty('FREEZER_CALIBRATION_FILE_ID'),token=p.getProperty('FREEZER_STAGING_API_TOKEN');
    if(!fileId||!token||! /^[a-f0-9]{64}$/.test(token))throw Error('CALIBRATION_CONFIGURATION_REQUIRED');
    var file=DriveApp.getFileById(fileId);
    if(file.isTrashed()||file.getName()!=='Freezer-calibration-latest.jpg'||file.getMimeType()!=='image/jpeg'||
       file.getSharingAccess()!==DriveApp.Access.PRIVATE||file.getEditors().length||file.getViewers().length)
      throw Error('CALIBRATION_TARGET_NOT_PRIVATE_JPEG');
    var b=file.getBlob().getBytes();
    if(b.length<4||b.length>262144)throw Error('REFERENCE_SIZE_INVALID');
    var fp=Utilities.computeDigest(Utilities.DigestAlgorithm.SHA_256,b).map(function(x){return ('0'+(x&255).toString(16)).slice(-2);}).join('').slice(0,16);
    var r;
    try {
      r=UrlFetchApp.fetch('https://freezer-monitor-staging.onrender.com/v1/camera/alignment-reference',{
        method:'post',contentType:'application/json',headers:{Authorization:'Bearer '+token},
        payload:JSON.stringify({image_b64:Utilities.base64Encode(b),fingerprint:fp}),
        followRedirects:false,validateHttpsCertificates:true,muteHttpExceptions:true
      });
    }catch(e){throw Error('ALIGNMENT_ENROLLMENT_NETWORK_ERROR');}
    if(r.getResponseCode()!==200)throw Error('ALIGNMENT_ENROLLMENT_HTTP_'+r.getResponseCode());
    var raw=r.getContentText(),d;
    if(raw.length>4000)throw Error('ALIGNMENT_RESPONSE_LIMIT');
    try{d=JSON.parse(raw);}catch(e){throw Error('ALIGNMENT_BAD_RESPONSE');}
    if(d.status!=='ALIGNMENT_REFERENCE_READY'||d.version!==1||d.fingerprint!==fp||d.monitoring_enabled!==false||
      typeof d.reference!=='string'||d.reference.length!==1872||! /^[A-Za-z0-9+/]+={0,2}$/.test(d.reference))
      throw Error('ALIGNMENT_BAD_RESPONSE');
    p.setProperty('FREEZER_PANEL_ALIGNMENT_V1',d.reference);
    console.log('ALIGNMENT_REFERENCE_ENROLLED fingerprint='+fp);
  }finally{lock.releaseLock();}
}

function freezerLogDisplayDiagnostics_(a) {
  if(!a || a.status!=='CALIBRATION_ONLY') {
    var allowed=['GRAY_DECODE_TIMEOUT','GRAY_DECODE_REJECTED','GRAY_DECODE_ERROR','ALIGNMENT_COMPUTE_ERROR','ALIGNMENT_MEMORY_LIMIT','ALIGNMENT_OUT_OF_FRAME'];
    console.log('DISPLAY_DIAGNOSTICS_UNAVAILABLE '+(a&&allowed.indexOf(a.reason)>=0?a.reason:'UNSPECIFIED'));
    return;
  }
  var t=a.alignment;
  if(t && ['ALIGNMENT_OK','ALIGNMENT_FAILED'].indexOf(t.status)>=0 &&
      [t.dx,t.dy,t.scale,t.angle,t.score,t.margin].every(Number.isFinite))
    console.log(t.status+' dx='+t.dx+' dy='+t.dy+' scale='+t.scale+' angle='+t.angle+' score='+t.score+' margin='+t.margin);
  else if(t && t.status==='ALIGNMENT_REFERENCE_REQUIRED') console.log(t.status);
  else console.log('ALIGNMENT_UNVERIFIED');
  var clock=typeof a.clock_candidate==='string' && /^\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d\+08:00$/.test(a.clock_candidate)?a.clock_candidate:'UNREADABLE';
  console.log('DISPLAY_DIAGNOSTICS camera_clock_candidate='+clock+' reading=UNVALIDATED');
  if(a.left&&a.right&&Number.isFinite(a.left.near_white_percent)&&Number.isFinite(a.right.near_white_percent))
    console.log('DISPLAY_BRIGHTNESS left_near_white_pct='+a.left.near_white_percent+' right_near_white_pct='+a.right.near_white_percent);
}
// Reanalyze existing latest JPEG, no camera request, no file write or reference reset.
function freezerVerifyPanelAlignment() {
  var lock=LockService.getScriptLock();
  if(!lock.tryLock(10000))throw Error('CALIBRATION_BUSY');
  try {
    var p=PropertiesService.getScriptProperties(),ref=p.getProperty('FREEZER_PANEL_ALIGNMENT_V1');
    var fileId=p.getProperty('FREEZER_CALIBRATION_FILE_ID'),token=p.getProperty('FREEZER_STAGING_API_TOKEN');
    if(!fileId||!token||! /^[a-f0-9]{64}$/.test(token)||!ref)throw Error('ALIGNMENT_CONFIGURATION_REQUIRED');
    var file=DriveApp.getFileById(fileId);
    if(file.isTrashed()||file.getName()!=='Freezer-calibration-latest.jpg'||file.getMimeType()!=='image/jpeg'||
       file.getSharingAccess()!==DriveApp.Access.PRIVATE||file.getEditors().length||file.getViewers().length)
      throw Error('CALIBRATION_TARGET_NOT_PRIVATE_JPEG');
    var b=file.getBlob().getBytes();
    if(b.length<4||b.length>262144)throw Error('REFERENCE_SIZE_INVALID');
    var fp=Utilities.computeDigest(Utilities.DigestAlgorithm.SHA_256,b).map(function(x){return ('0'+(x&255).toString(16)).slice(-2);}).join('').slice(0,16);
    var r;
    try {
      r=UrlFetchApp.fetch('https://freezer-monitor-staging.onrender.com/v1/camera/alignment-reference',{
        method:'post',contentType:'application/json',headers:{Authorization:'Bearer '+token},
        payload:JSON.stringify({image_b64:Utilities.base64Encode(b),fingerprint:fp,alignment_reference:ref}),
        followRedirects:false,validateHttpsCertificates:true,muteHttpExceptions:true
      });
    }catch(e){throw Error('ALIGNMENT_VERIFY_NETWORK_ERROR');}
    if(r.getResponseCode()!==200)throw Error('ALIGNMENT_VERIFY_HTTP_'+r.getResponseCode());
    var raw=r.getContentText(),d;
    if(raw.length>4000)throw Error('ALIGNMENT_RESPONSE_LIMIT');
    try{d=JSON.parse(raw);}catch(e){throw Error('ALIGNMENT_BAD_RESPONSE');}
    if(d.status!=='ALIGNMENT_SAMPLE_INSPECTED'||d.fingerprint!==fp||d.monitoring_enabled!==false)throw Error('ALIGNMENT_BAD_RESPONSE');
    freezerLogDisplayDiagnostics_(d.diagnostics);
    console.log('ALIGNMENT_SAMPLE_INSPECTED fingerprint='+fp);
  }finally{lock.releaseLock();}
}
