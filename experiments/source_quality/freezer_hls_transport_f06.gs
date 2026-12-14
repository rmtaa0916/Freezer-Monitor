// Manual, single-profile transport comparison. It starts one HLS stream but
// never publishes an image, changes monitoring, or accepts a temperature.
function freezerHlsTransportDiagnosticF06(){freezerHlsTransportF06_(false);}
function freezerHlsTransportDiagnosticReceiptF06(){freezerHlsTransportF06_(true);}

function freezerHlsTransportF06_(lookup){
  var lock=LockService.getScriptLock();
  if(!lock.tryLock(10000))throw Error('HLS_TRANSPORT_BUSY');
  try{
    var p=PropertiesService.getScriptProperties(),key='FREEZER_HLS_TRANSPORT_F06_JOURNAL';
    var token=p.getProperty('FREEZER_STAGING_API_TOKEN'),did=p.getProperty('FREEZER_EXPECTED_DEVICE_ID');
    if(!/^[a-f0-9]{64}$/.test(token||'')||!/^[0-9]{1,24}$/.test(did||''))throw Error('HLS_TRANSPORT_CONFIG_REQUIRED');
    var old=p.getProperty(key),j,s;
    if(lookup){
      if(!old)throw Error('HLS_TRANSPORT_JOURNAL_MISSING');
      j=JSON.parse(old);
      if(j.version!==1||j.state!=='DISPATCHED'||j.profile!==2||!Number.isInteger(j.revision)||j.revision<1||!/^\d{13}-[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/.test(j.request_id))throw Error('HLS_TRANSPORT_JOURNAL_INVALID');
    }else{
      if(old!==null)throw Error('HLS_TRANSPORT_ALREADY_STARTED_USE_RECEIPT');
      s=freezerVaultRead_();
      if(!Number.isInteger(s.revision)||s.revision<1||typeof s.envelope!=='string')throw Error('HLS_TRANSPORT_VAULT_REQUIRED');
      j={version:1,state:'PENDING',profile:2,revision:s.revision,
         request_id:String(Date.now())+'-'+Utilities.getUuid().toLowerCase()};
      p.setProperty(key,JSON.stringify(j));
    }
    var body=lookup?{request_id:j.request_id}:
      {revision:s.revision,envelope:s.envelope,expected_device_id:did,video_attribute:2,intent:'compare-hls-transport'};
    var options={method:'post',contentType:'application/json',headers:{Authorization:'Bearer '+token},payload:JSON.stringify(body),
                 followRedirects:false,validateHttpsCertificates:true,muteHttpExceptions:true};
    var path=lookup?'hls-transport-receipt':'hls-transport-diagnostic';
    if(!lookup){
      if(j.state!=='PENDING')throw Error('HLS_TRANSPORT_NO_REDISPATCH');
      options.headers['X-Freezer-Request-Id']=j.request_id;
      j.state='DISPATCHED';p.setProperty(key,JSON.stringify(j));
    }
    console.log('HLS_TRANSPORT_REQUEST id='+j.request_id+' lookup='+lookup);
    var response;
    try{response=UrlFetchApp.fetch('https://freezer-monitor-staging.onrender.com/v1/camera/'+path,options);}
    catch(e){throw Error('HLS_TRANSPORT_NETWORK_UNCERTAIN_USE_RECEIPT');}
    var code=response.getResponseCode();
    if(code!==200)throw Error('HLS_TRANSPORT_HTTP_'+code+(lookup?'':'_USE_RECEIPT'));
    var raw=response.getContentText();if(raw.length>16000)throw Error('HLS_TRANSPORT_RESPONSE_LIMIT');
    var d;try{d=JSON.parse(raw);}catch(e){throw Error('HLS_TRANSPORT_RESPONSE_INVALID');}
    var evidence=freezerHlsTransportValidateF06_(d,j);
    j.state='COMPLETE';j.result={status:d.status,profile:d.profile||j.profile,host:d.host||null,
      https_status:d.https_status,https_content_type:d.https_content_type,https_elapsed_ms:d.https_elapsed_ms,
      playlist_valid:d.playlist_valid,playlist_bytes_read:d.playlist_bytes_read,https_error:d.https_error,
      ffmpeg_status:d.ffmpeg_status,ffmpeg_elapsed_ms:d.ffmpeg_elapsed_ms,jpeg_valid:d.jpeg_valid,
      jpeg_bytes:d.jpeg_bytes,stream_cleanup_status:d.stream_cleanup_status,
      provisioning:evidence.provisioning,transport_classification:evidence.transport_classification,
      monitoring_enabled:false,fresh_frame_verified:false,reading:null,validated:false};
    p.setProperty(key,JSON.stringify(j));
    console.log('HLS_TRANSPORT_RESULT '+JSON.stringify(j.result));
  }finally{lock.releaseLock();}
}

function freezerHlsTransportValidateF06_(d,j){
  var setupStatuses=['CAPTURE_BUSY','FRAME_DECODE_FAILED','TARGET_IDENTITY_MISMATCH','TARGET_OFFLINE',
    'STREAM_ACTION_REJECTED','NO_HLS_ADDRESS','NO_UNIQUE_HLS_ADDRESS','CAPTURE_FAILED'];
  if(!d||d.request_id!==j.request_id||d.revision!==j.revision||d.monitoring_enabled!==false||
     d.fresh_frame_verified!==false||d.reading!==null||d.validated!==false)throw Error('HLS_TRANSPORT_RESPONSE_INVALID');
  var setup=setupStatuses.indexOf(d.status)>=0;
  if(!setup&&d.status!=='HLS_TRANSPORT_DIAGNOSTIC_COMPLETE')throw Error('HLS_TRANSPORT_RESPONSE_INVALID');
  var hosts=/^(?:[a-z0-9-]+\.)*livestreaming\.io\.mi\.com$/;
  var contentTypes=['MPEGURL','TEXT','OTHER','MISSING'];
  var errors=[null,'TLS_ERROR','TIMEOUT','HTTP_PROTOCOL_ERROR','NETWORK_ERROR'];
  var cleanup=['NOT_NEEDED','STOP_CONFIRMED','STOP_REJECTED','STOP_FAILED'];
  var ffmpeg=['NOT_RUN','JPEG_DECODED','UPSTREAM_RATE_LIMIT','UPSTREAM_ACCESS_REJECTED','UPSTREAM_NOT_FOUND',
    'UPSTREAM_UNAVAILABLE','UPSTREAM_TIMEOUT','UPSTREAM_CONNECTION_FAILED','PROTOCOL_BLOCKED',
    'STREAM_FORMAT_INVALID','STREAM_PROBE_FAILED','FFMPEG_NONZERO_EXIT','DECODER_TIMEOUT',
    'DECODER_START_FAILED','EMPTY_FRAME','JPEG_INVALID','FFMPEG_FAILED'];
  function elapsed(v){return Number.isInteger(v)&&v>=0&&v<=60000;}
  if(d.profile!==j.profile||
     !(d.host===null||(typeof d.host==='string'&&hosts.test(d.host)))||
     !(d.https_status===null||(Number.isInteger(d.https_status)&&d.https_status>=100&&d.https_status<=599))||
     contentTypes.indexOf(d.https_content_type)<0||
     !(d.https_elapsed_ms===null||elapsed(d.https_elapsed_ms))||
     typeof d.playlist_valid!=='boolean'||!Number.isInteger(d.playlist_bytes_read)||
     d.playlist_bytes_read<0||d.playlist_bytes_read>262145||errors.indexOf(d.https_error)<0||
     ffmpeg.indexOf(d.ffmpeg_status)<0||!(d.ffmpeg_elapsed_ms===null||elapsed(d.ffmpeg_elapsed_ms))||
     typeof d.jpeg_valid!=='boolean'||!Number.isInteger(d.jpeg_bytes)||d.jpeg_bytes<0||d.jpeg_bytes>1000000)
    throw Error('HLS_TRANSPORT_RESPONSE_INVALID');
  if(cleanup.indexOf(d.stream_cleanup_status)<0||setup!==(d.ffmpeg_status==='NOT_RUN')||
     (d.playlist_valid&&d.https_status!==200)||
     (d.jpeg_valid&&(d.ffmpeg_status!=='JPEG_DECODED'||d.jpeg_bytes<4))||
     (!d.jpeg_valid&&d.jpeg_bytes!==0)||(!setup&&d.stream_cleanup_status==='NOT_NEEDED')||
     (setup&&(d.https_status!==null||d.playlist_valid||d.jpeg_valid)))
    throw Error('HLS_TRANSPORT_RESPONSE_INVALID');
  return freezerHlsTransportProvisioningF06_(d);
}

// Explicit schema projection: never persist raw provisioning outputs,
// receiver identifiers, authorization values, addresses or unknown fields.
function freezerHlsTransportProvisioningF06_(d){
  function invalid(){throw Error('HLS_TRANSPORT_PROVISIONING_INVALID');}
  function has(o,k){return Object.prototype.hasOwnProperty.call(o,k);}
  function inSet(v,a){return a.indexOf(v)>=0;}
  var hp=has(d,'provisioning'),hc=has(d,'transport_classification');
  if(!hp&&!hc)return {provisioning:null,transport_classification:'LEGACY_METADATA_UNAVAILABLE'};
  if(hp!==hc)invalid();
  var p=d.provisioning,c=d.transport_classification;
  if(p===null){
    if(c!=='NOT_RUN'||d.ffmpeg_status!=='NOT_RUN')invalid();
    return {provisioning:null,transport_classification:'NOT_RUN'};
  }
  var keys=['provisioning_status','response_shape','expiration_kind','expiration_state',
    'expiration_remaining_s','receiver_present','stream_token_present'];
  if(!p||typeof p!=='object'||Array.isArray(p)||Object.keys(p).length!==keys.length||
     !keys.every(function(k){return has(p,k);}))invalid();
  var s=p.provisioning_status,k=p.expiration_kind,e=p.expiration_state,t=p.expiration_remaining_s;
  var admitted=inSet(s,['READY','EXPIRATION_UNVERIFIED']);
  var rejects=['EXPECTED_DEVICE_INVALID','RESPONSE_INVALID','ACTION_REJECTED','TARGET_IDENTITY_MISMATCH',
    'ACTION_ID_MISMATCH','RESPONSE_SHAPE_REVIEW_REQUIRED','UNTRUSTED_STREAM_ADDRESS',
    'RESPONSE_FIELD_TYPE_INVALID','AMBIGUOUS_STREAM_ADDRESS','STREAM_EXPIRATION_GUARD','EXPIRATION_INVALID'];
  var timed=inSet(k,['DURATION_SECONDS','UNIX_SECONDS','UNIX_MILLISECONDS']);
  var full=inSet(p.response_shape,['POSITIONAL','TAGGED']);
  if((!admitted&&!inSet(s,rejects))||
     !inSet(p.response_shape,['UNKNOWN','LEGACY_URL_ONLY','POSITIONAL','TAGGED'])||
     (!timed&&!inSet(k,['MISSING','INVALID']))||
     !inSet(e,['UNVERIFIED','READY','EXPIRED','NEAR_EXPIRY','OUT_OF_RANGE'])||
     typeof p.receiver_present!=='boolean'||typeof p.stream_token_present!=='boolean')invalid();
  if(e==='READY'&&(!timed||!full||!Number.isInteger(t)||t<11||t>3600))invalid();
  if(e==='NEAR_EXPIRY'&&(!timed||!full||!Number.isInteger(t)||t<1||t>10))invalid();
  if(e==='EXPIRED'&&(!timed||!full||t!==0))invalid();
  if(e==='OUT_OF_RANGE'&&(!timed||!full||t!==null))invalid();
  if(e==='UNVERIFIED'&&(!inSet(k,['MISSING','INVALID'])||t!==null))invalid();
  if(p.response_shape==='LEGACY_URL_ONLY'&&(p.receiver_present||p.stream_token_present))invalid();
  if(s==='READY'&&e!=='READY')invalid();
  if(s==='EXPIRATION_UNVERIFIED'&&(k!=='MISSING'||e!=='UNVERIFIED'||p.response_shape==='UNKNOWN'))invalid();
  if(s==='STREAM_EXPIRATION_GUARD'&&!inSet(e,['EXPIRED','NEAR_EXPIRY']))invalid();
  if(s==='EXPIRATION_INVALID'&&!(k==='INVALID'&&e==='UNVERIFIED'||e==='OUT_OF_RANGE'))invalid();
  if(!admitted&&!inSet(s,['STREAM_EXPIRATION_GUARD','EXPIRATION_INVALID'])&&
     (k!=='MISSING'||e!=='UNVERIFIED'))invalid();
  var expected;
  if(!admitted){
    if(d.ffmpeg_status!=='NOT_RUN'||d.https_status!==null||d.playlist_valid||d.jpeg_valid)invalid();
    expected='PROVISIONING_REJECTED';
  }else if(d.ffmpeg_status==='NOT_RUN'){
    expected='NOT_RUN';
  }else if(d.https_status===404&&d.ffmpeg_status==='UPSTREAM_NOT_FOUND'){
    expected=e==='READY'?'UPSTREAM_PLAYLIST_404_FRESH_PROVISIONING':'UPSTREAM_PLAYLIST_404_EXPIRATION_UNVERIFIED';
  }else if(d.https_status===200&&d.playlist_valid===true){
    expected=d.ffmpeg_status==='JPEG_DECODED'?'PLAYLIST_AND_DECODER_OK_FRESHNESS_UNVERIFIED':'PLAYLIST_OK_DECODER_NOT_VERIFIED';
  }else expected='TRANSPORT_UNRESOLVED';
  if(c!==expected)invalid();
  return {provisioning:{provisioning_status:s,response_shape:p.response_shape,expiration_kind:k,
    expiration_state:e,expiration_remaining_s:t,receiver_present:p.receiver_present,
    stream_token_present:p.stream_token_present},transport_classification:c};
}

// Read-only admission check. Never call Render or change the journal.
function freezerHlsTransportPreflightF06(){
  var lock=LockService.getScriptLock();
  if(!lock.tryLock(10000))return {status:'BUSY',journal:'UNVERIFIED'};
  try{
    var p=PropertiesService.getScriptProperties();
    var raw=p.getProperty('FREEZER_HLS_TRANSPORT_F06_JOURNAL');
    var state='ABSENT';
    if(raw!==null){
      try{
        var j=JSON.parse(raw);
        state=j&&j.version===1&&['PENDING','DISPATCHED','COMPLETE'].indexOf(j.state)>=0?j.state:'INVALID';
      }catch(e){state='INVALID';}
    }
    return {status:'PREFLIGHT_COMPLETE',journal:state};
  }finally{lock.releaseLock();}
}
