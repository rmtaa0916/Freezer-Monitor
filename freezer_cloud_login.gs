// Manual owner-approved Xiaomi consent. No camera requests or triggers.
// Restrict project editors. Never paste the callback in chat or source code.
// Add alongside freezer_session_store.gs and the working staging transport.
function freezerCloudLoginRequest_(route, data) {
  if (route !== 'begin' && route !== 'finish') throw Error('INVALID_LOGIN_ROUTE');
  var token=PropertiesService.getScriptProperties().getProperty('FREEZER_STAGING_API_TOKEN');
  if (!token || !/^[a-f0-9]{64}$/.test(token)) throw Error('STAGING_TOKEN_REQUIRED');
  var res;
  try {
    res=UrlFetchApp.fetch('https://freezer-monitor-staging.onrender.com/v1/cloud-login/'+route,{
      method:'post',contentType:'application/json',
      headers:{Authorization:'Bearer '+token},payload:JSON.stringify(data),
      followRedirects:false,validateHttpsCertificates:true,muteHttpExceptions:true
    });
  } catch(e) {throw Error('CLOUD_LOGIN_NETWORK_ERROR');}
  if (res.getResponseCode()!==200) throw Error('CLOUD_LOGIN_HTTP_'+res.getResponseCode());
  var raw=res.getContentText();
  if (raw.length>14000) throw Error('CLOUD_LOGIN_RESPONSE_LIMIT');
  try {return JSON.parse(raw);} catch(e){throw Error('CLOUD_LOGIN_BAD_RESPONSE');}
}
function freezerCloudBeginLogin() {
  var l=LockService.getScriptLock();
  if (!l.tryLock(10000)) throw Error('LOGIN_BUSY');
  try {
    var p=PropertiesService.getScriptProperties();
    if (p.getProperty('FREEZER_SESSION_ENVELOPE_V1')!==null) throw Error('LIVE_SESSION_EXISTS');
    if (p.getProperty('FREEZER_LOGIN_PENDING')!==null) throw Error('LOGIN_PENDING_EXISTS');
    var r=freezerCloudLoginRequest_('begin',{intent:'authorize-own-xiaomi-camera'});
    if (r.status!=='CONSENT_REQUIRED' || typeof r.authorization_url!=='string' ||
        !/^https:\/\/account\.xiaomi\.com\/oauth2\/authorize\?/.test(r.authorization_url) ||
        r.authorization_url.length>4096 || freezerVaultParse_(r.pending).rev!==1)
      throw Error('CLOUD_LOGIN_BAD_RESPONSE');
    p.setProperties({FREEZER_LOGIN_PENDING:r.pending,FREEZER_LOGIN_URL:r.authorization_url});
    console.log('CLOUD_CONSENT_REQUIRED: open FREEZER_LOGIN_URL from Script Properties');
  } finally {l.releaseLock();}
}
function freezerCloudFinishLogin() {
  var l=LockService.getScriptLock();
  if (!l.tryLock(10000)) throw Error('LOGIN_BUSY');
  try {
    var p=PropertiesService.getScriptProperties();
    if (p.getProperty('FREEZER_SESSION_ENVELOPE_V1')!==null) throw Error('LIVE_SESSION_EXISTS');
    var pending=p.getProperty('FREEZER_LOGIN_PENDING');
    var callback=p.getProperty('FREEZER_LOGIN_CALLBACK');
    if (!pending || !callback) throw Error('LOGIN_CALLBACK_REQUIRED');
    if (callback.length>4096 || !/^http:\/\/homeassistant\.local:8123\/api\/webhook\//.test(callback))
      throw Error('LOGIN_CALLBACK_INVALID');
    // Consume challenge locally before the single exchange; never auto-retry.
    p.deleteProperty('FREEZER_LOGIN_CALLBACK');
    p.deleteProperty('FREEZER_LOGIN_PENDING');
    p.deleteProperty('FREEZER_LOGIN_URL');
    var r=freezerCloudLoginRequest_('finish',{pending:pending,callback:callback});
    if (r.status!=='CLOUD_AUTHORIZED' || r.revision!==1 || r.monitoring_enabled!==false ||
        !Number.isInteger(r.expires_in) || r.expires_in<=0)
      throw Error('CLOUD_LOGIN_BAD_RESPONSE');
    p.setProperty('FREEZER_SESSION_ENVELOPE_V1',freezerVaultNext_(null,0,r.envelope));
    console.log('CLOUD_AUTHORIZED: encrypted session revision=1; monitoring disabled');
  } finally {l.releaseLock();}
}
function freezerCloudCancelPendingLogin() {
  var l=LockService.getScriptLock();
  if (!l.tryLock(10000)) throw Error('LOGIN_BUSY');
  try {
    var p=PropertiesService.getScriptProperties();
    ['FREEZER_LOGIN_PENDING','FREEZER_LOGIN_URL','FREEZER_LOGIN_CALLBACK'].forEach(function(k){p.deleteProperty(k);});
    console.log('PENDING_LOGIN_CLEARED');
  } finally {l.releaseLock();}
}
