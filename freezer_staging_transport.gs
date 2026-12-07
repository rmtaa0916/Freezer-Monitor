// Manual synthetic transport check only. No live credentials or triggers.
function freezerTestCloudSessionRoundTrip() {
  var lock = LockService.getScriptLock();
  if (!lock.tryLock(10000)) throw Error('STAGING_BUSY');
  try {
    var p = PropertiesService.getScriptProperties();
    var token = p.getProperty('FREEZER_STAGING_API_TOKEN');
    if (!token || !/^[a-f0-9]{64}$/.test(token)) throw Error('STAGING_TOKEN_REQUIRED');
    var old = p.getProperty('FREEZER_STAGING_ENVELOPE_V1');
    var rev = old === null ? 0 : freezerVaultParse_(old).rev;
    var rid = Utilities.getUuid();
    var response;
    try {
      response = UrlFetchApp.fetch('https://freezer-monitor-staging.onrender.com/v1/staging/session-check', {
        method:'post', contentType:'application/json',
        headers:{Authorization:'Bearer '+token},
        payload:JSON.stringify({request_id:rid,revision:rev,envelope:old}),
        followRedirects:false,validateHttpsCertificates:true,muteHttpExceptions:true
      });
    } catch (e) { throw Error('STAGING_NETWORK_ERROR'); }
    if (response.getResponseCode() !== 200) throw Error('STAGING_HTTP_'+response.getResponseCode());
    var raw = response.getContentText();
    if (raw.length > 9000) throw Error('STAGING_RESPONSE_LIMIT');
    var data;
    try {data=JSON.parse(raw);} catch(e) {throw Error('STAGING_BAD_RESPONSE');}
    if (data.status!=='SYNTHETIC_SESSION_OK' || data.request_id!==rid ||
        data.revision!==rev+1 || data.camera_authorized!==false || data.monitoring_enabled!==false)
      throw Error('STAGING_BAD_RESPONSE');
    var next=freezerVaultNext_(old,rev,data.envelope);
    p.setProperty('FREEZER_STAGING_ENVELOPE_V1',next);
    console.log('STAGING_SESSION_ROUND_TRIP_OK revision='+data.revision);
  } finally {lock.releaseLock();}
}
