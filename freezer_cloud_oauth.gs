/** Experimental Xiaomi OAuth adapter, not deployed. No embedded credentials.
 * Caller must have a Xiaomi-approved OAuth client and authorize its own camera.
 * No token or returned stream URL should be logged or put in a spreadsheet.
 * Use a private Apps Script project; install no triggers until live validation.
 */
function freezerCloudActionRequest(config, accessToken, resolution) {
  if (!config || !/^https:\/\/(?:[a-z]{2}\.)?ha\.api\.io\.mi\.com$/.test(config.baseUrl)) throw new Error('UNVERIFIED_API_HOST');
  if (!/^\d+$/.test(String(config.clientId || '')) || !/^\d+$/.test(String(config.deviceId || ''))) throw new Error('CONFIG_REQUIRED');
  if (typeof accessToken !== 'string' || !/^[\x21-\x7e]+$/.test(accessToken)) throw new Error('AUTH_REQUIRED');
  if (![1,2,3].includes(resolution)) throw new Error('INVALID_RESOLUTION');
  return {url: config.baseUrl + '/app/v2/miotspec/action', options: {
    method:'post', contentType:'application/json',
    headers:{'X-Client-BizId':'haapi','X-Client-AppId':String(config.clientId),'Authorization':'Bearer '+accessToken},
    payload:JSON.stringify({params:{did:String(config.deviceId),siid:7,aiid:1,in:[resolution]}}),
    muteHttpExceptions:true,followRedirects:false,validateHttpsCertificates:true
  }};
}
function freezerCloudReadAction(httpStatus, body, headers) {
  if ([429,503].includes(httpStatus)) {
    const name=Object.keys(headers || {}).find(k=>k.toLowerCase()==='retry-after');
    const delay=name ? String(headers[name]) : '';
    return {status:'BACKOFF',retryAfter:delay};
  }
  if ([401,403].includes(httpStatus)) return {status:'AUTHORIZATION_REQUIRED'};
  if (httpStatus!==200) return {status:'HTTP_FAILURE',httpStatus:httpStatus};
  let parsed;
  try {parsed=JSON.parse(body);} catch (_) {return {status:'INVALID_RESPONSE'};}
  const action=parsed && parsed.result;
  if (!parsed || parsed.code!==0 || !action || action.code!==0) return {status:'ACTION_REJECTED'};
  const out=action.out;
  if (!Array.isArray(out)) return {status:'NO_STREAM'};
  const candidates=out.map(v=>v && typeof v==='object' ? v.value : v).filter(v=>typeof v==='string' && /^https:\/\/(?:[a-z0-9-]+\.)*livestreaming\.io\.mi\.com\//i.test(v) && /\.m3u8(?:[?#]|$)/i.test(v));
  if(candidates.length!==1) return {status:'NO_UNIQUE_TRUSTED_STREAM'};
  // Intentionally return no URL: this is an authorization/response-shape probe.
  return {status:'STREAM_ADDRESS_RECEIVED',freshFrameVerified:false};
}
function freezerCloudProbe(config, accessToken, resolution, fetcher) {
  const req=freezerCloudActionRequest(config,accessToken,resolution);
  let response;
  try {response=(fetcher || ((url, options)=>UrlFetchApp.fetch(url,options)))(req.url,req.options);} catch (_) {return {status:'TRANSPORT_FAILURE'};}
  return freezerCloudReadAction(response.getResponseCode(),response.getContentText(),response.getAllHeaders());
}
