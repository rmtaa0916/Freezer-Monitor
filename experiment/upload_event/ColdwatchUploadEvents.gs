/** Opt-in HMAC-authenticated notification; no camera session or alarm action. */
function cwEventMessage_(d) {
  return ['cw-ha-event-v1',d.event_id,String(d.captured_at),d.fingerprint,String(d.issued_at)].join('\n');
}
function cwEventAuth_(d, key, now) {
  if (!d || typeof d!=='object' || Array.isArray(d) ||
      Object.keys(d).sort().join(',')!=='captured_at,event_id,fingerprint,issued_at,sig,v' ||
      d.v!==1 || typeof key!=='string' || !/^[a-f0-9]{64}$/.test(key) ||
      typeof d.event_id!=='string' || !/^[0-9]{13}-[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/.test(d.event_id) ||
      typeof d.fingerprint!=='string' || !/^[a-f0-9]{16}$/.test(d.fingerprint) ||
      !Number.isSafeInteger(d.captured_at) || !Number.isSafeInteger(d.issued_at) ||
      Math.abs(now-d.issued_at)>30 || now-d.captured_at>120 || d.captured_at-now>10 ||
      typeof d.sig!=='string' || !/^[a-f0-9]{64}$/.test(d.sig)) return false;
  var expected=Utilities.computeHmacSha256Signature(cwEventMessage_(d),key,Utilities.Charset.UTF_8)
    .map(function(b){return ('0'+((b+256)%256).toString(16)).slice(-2);}).join('');
  var diff=0;
  for(var i=0;i<64;i++)diff|=expected.charCodeAt(i)^d.sig.charCodeAt(i);
  return diff===0;
}
function cwEventReply_(status,d) {
  var r={status:status};
  if(d){r.event_id=d.event_id;r.fingerprint=d.fingerprint;}
  return ContentService.createTextOutput(JSON.stringify(r)).setMimeType(ContentService.MimeType.JSON);
}
function cwEventExisting_(tab,event,now) {
  var last=tab.getLastRow();
  if(last<2)return null;
  var first=Math.max(2,last-999);
  var rows=tab.getRange(first,1,last-first+1,3).getValues();
  if(rows.some(function(r){return r[2]===event.fingerprint;}))return 'EVENT_DUPLICATE';
  if(rows.some(function(r){return Math.floor(new Date(r[0]).getTime()/300000)===Math.floor(now/300000);}))
    return 'EVENT_BUCKET_FILLED';
  return null;
}
function doPost(e) {
  try {
    var p=PropertiesService.getScriptProperties();
    if(p.getProperty('FREEZER_EVENT_ADVISORY_ENABLED_V1')!=='1' ||
       p.getProperty('FREEZER_MAIN_ADVISORY_MONITORING_V1')!=='1')return cwEventReply_('EVENT_DISABLED');
    var raw=e&&e.postData&&e.postData.contents;
    if(typeof raw!=='string'||raw.length>1024)return cwEventReply_('EVENT_REJECTED');
    var d=JSON.parse(raw),now=Math.floor(Date.now()/1000);
    if(!cwEventAuth_(d,p.getProperty('FREEZER_EVENT_HMAC_V1'),now))return cwEventReply_('EVENT_REJECTED');
    try {
      var status=freezerIntegratedCheck_(false,null,false,true,{event_id:d.event_id,captured_at:d.captured_at,fingerprint:d.fingerprint});
      if(['EVENT_RECORDED','EVENT_DUPLICATE','EVENT_BUCKET_FILLED','EVENT_NO_ADVISORY','EVENT_EXPIRED'].indexOf(status)<0)
        status='EVENT_RETRY';
      return cwEventReply_(status,d);
    }catch(ex){return cwEventReply_('EVENT_RETRY',d);}
  }catch(ex){return cwEventReply_('EVENT_REJECTED');}
}

