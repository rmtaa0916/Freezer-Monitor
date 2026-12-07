// Manual one-frame proof only. No scheduled monitoring, no exported image.
function freezerCloudCheckFrame() {
  var lock=LockService.getScriptLock();
  if(!lock.tryLock(10000)) throw Error('FRAME_CHECK_BUSY');
  try {
    var p=PropertiesService.getScriptProperties(), s=freezerVaultRead_();
    var did=p.getProperty('FREEZER_EXPECTED_DEVICE_ID'), token=p.getProperty('FREEZER_STAGING_API_TOKEN');
    if(!did || !/^[0-9]{1,24}$/.test(did)) throw Error('EXPECTED_DEVICE_ID_REQUIRED');
    if(!token || !/^[a-f0-9]{64}$/.test(token) || s.revision<1) throw Error('CLOUD_SESSION_REQUIRED');
    var r;
    try {
      r=UrlFetchApp.fetch('https://freezer-monitor-staging.onrender.com/v1/camera/frame-check',{
        method:'post',contentType:'application/json',headers:{Authorization:'Bearer '+token},
        payload:JSON.stringify({revision:s.revision,envelope:s.envelope,expected_device_id:did}),
        followRedirects:false,validateHttpsCertificates:true,muteHttpExceptions:true
      });
    } catch(e) {throw Error('FRAME_CHECK_NETWORK_ERROR');}
    if(r.getResponseCode()!==200) throw Error('FRAME_CHECK_HTTP_'+r.getResponseCode());
    var d;
    try {d=JSON.parse(r.getContentText());} catch(e){throw Error('FRAME_CHECK_BAD_RESPONSE');}
    var statuses=['JPEG_DECODED','CAPTURE_BUSY','TARGET_IDENTITY_MISMATCH','TARGET_OFFLINE','STREAM_ACTION_REJECTED','NO_HLS_ADDRESS','NO_UNIQUE_HLS_ADDRESS','FRAME_DECODE_FAILED','CAPTURE_FAILED'];
    if(statuses.indexOf(d.status)<0 || d.revision!==s.revision || d.monitoring_enabled!==false || d.fresh_frame_verified!==false) throw Error('FRAME_CHECK_BAD_RESPONSE');
    if(d.status==='JPEG_DECODED'){
      if(!Number.isInteger(d.jpeg_bytes)||d.jpeg_bytes<4||d.jpeg_bytes>1000000||! /^[a-f0-9]{16}$/.test(d.fingerprint)) throw Error('FRAME_CHECK_BAD_RESPONSE');
      console.log('JPEG_DECODED bytes='+d.jpeg_bytes+' fingerprint='+d.fingerprint+' freshness=UNVERIFIED');
    }else console.log(d.status);
  }finally{lock.releaseLock();}
}
