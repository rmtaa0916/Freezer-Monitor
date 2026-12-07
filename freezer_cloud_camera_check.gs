// Manual read-only discovery: requires the already-authorized cloud session.
// Never logs an envelope or credentials. Does not start streaming or renew tokens.
function freezerCloudCheckCamera() {
  var l=LockService.getScriptLock();
  if (!l.tryLock(10000)) throw Error('CAMERA_CHECK_BUSY');
  try {
    var p=PropertiesService.getScriptProperties();
    var s=freezerVaultRead_();
    var token=p.getProperty('FREEZER_STAGING_API_TOKEN');
    if (!token || !/^[a-f0-9]{64}$/.test(token) || s.revision<1) throw Error('CLOUD_SESSION_REQUIRED');
    var r;
    try {
      r=UrlFetchApp.fetch('https://freezer-monitor-staging.onrender.com/v1/camera/check',{
        method:'post',contentType:'application/json',headers:{Authorization:'Bearer '+token},
        payload:JSON.stringify({revision:s.revision,envelope:s.envelope}),
        followRedirects:false,validateHttpsCertificates:true,muteHttpExceptions:true
      });
    } catch(e) {throw Error('CAMERA_CHECK_NETWORK_ERROR');}
    if(r.getResponseCode()!==200) throw Error('CAMERA_CHECK_HTTP_'+r.getResponseCode());
    var d;
    try {d=JSON.parse(r.getContentText());} catch(e){throw Error('CAMERA_CHECK_BAD_RESPONSE');}
    var statuses=['TARGET_CAMERA_FOUND','TARGET_CAMERA_NOT_UNIQUE','TARGET_HOME_NOT_UNIQUE','TARGET_HOME_EMPTY_OR_LIMIT','SESSION_EXPIRED'];
    if(statuses.indexOf(d.status)<0 || d.revision!==s.revision || d.monitoring_enabled!==false ||
       !Number.isInteger(d.matches) || typeof d.online!=='boolean') throw Error('CAMERA_CHECK_BAD_RESPONSE');
    console.log(d.status+' matches='+d.matches+' online='+d.online+' revision='+d.revision);
  } finally {l.releaseLock();}
}
