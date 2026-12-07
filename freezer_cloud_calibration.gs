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
    var r;
    try {
      r=UrlFetchApp.fetch('https://freezer-monitor-staging.onrender.com/v1/camera/calibration',{
        method:'post',contentType:'application/json',headers:{Authorization:'Bearer '+token},
        payload:JSON.stringify({revision:s.revision,envelope:s.envelope,expected_device_id:did}),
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
    if(d.diagnostics && d.diagnostics.status==='CALIBRATION_ONLY') {
      var a=d.diagnostics;
      var clock=typeof a.clock_candidate==='string' && /^\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d\+08:00$/.test(a.clock_candidate) ? a.clock_candidate : 'UNREADABLE';
      if(a.left && a.right && Number.isFinite(a.left.near_white_percent) && Number.isFinite(a.right.near_white_percent))
        console.log('DISPLAY_DIAGNOSTICS camera_clock_candidate='+clock+' left_near_white_pct='+a.left.near_white_percent+' right_near_white_pct='+a.right.near_white_percent+' reading=UNVALIDATED');
    }
    console.log('CALIBRATION_SAMPLE_REPLACED '+file.getUrl()+' fingerprint='+fp+' freshness=UNVERIFIED');
  }finally{lock.releaseLock();}
}
