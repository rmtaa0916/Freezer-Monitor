// Manual one-time capture to your own My Drive, not a public URL.
// Keep project and Drive permissions restricted. No triggers or temperature readings.
function freezerCaptureCalibrationSample() {
  var lock=LockService.getScriptLock();
  if (!lock.tryLock(10000)) throw Error('CALIBRATION_BUSY');
  try {
    var p=PropertiesService.getScriptProperties(),s=freezerVaultRead_();
    var did=p.getProperty('FREEZER_EXPECTED_DEVICE_ID'),token=p.getProperty('FREEZER_STAGING_API_TOKEN');
    if (!did || !/^[0-9]{1,24}$/.test(did) || !token || !/^[a-f0-9]{64}$/.test(token) || s.revision<1)
      throw Error('CALIBRATION_CONFIGURATION_REQUIRED');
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
    var name='Freezer-calibration-'+Utilities.formatDate(new Date(),'Asia/Manila','yyyyMMdd-HHmmss')+'.jpg';
    var file=DriveApp.createFile(Utilities.newBlob(b,'image/jpeg',name));
    try{
      if(file.getSharingAccess()!==DriveApp.Access.PRIVATE || file.getEditors().length!==0 || file.getViewers().length!==0)
        throw Error('CALIBRATION_SHARING_NOT_PRIVATE');
    }catch(e){
      try{file.setTrashed(true);}catch(ignored){}
      throw Error('CALIBRATION_PRIVACY_CHECK_FAILED');
    }
    console.log('CALIBRATION_SAMPLE_SAVED '+file.getUrl()+' fingerprint='+fp+' freshness=UNVERIFIED');
  }finally{lock.releaseLock();}
}
