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
      if(j.version!==1||j.state!=='DISPATCHED'||!/^\d{13}-[0-9a-f-]{36}$/.test(j.request_id))throw Error('HLS_TRANSPORT_JOURNAL_INVALID');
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
    freezerHlsTransportValidateF06_(d,j);
    j.state='COMPLETE';j.result={status:d.status,profile:d.profile||j.profile,host:d.host||null,
      https_status:d.https_status,https_content_type:d.https_content_type,https_elapsed_ms:d.https_elapsed_ms,
      playlist_valid:d.playlist_valid,playlist_bytes_read:d.playlist_bytes_read,https_error:d.https_error,
      ffmpeg_status:d.ffmpeg_status,ffmpeg_elapsed_ms:d.ffmpeg_elapsed_ms,jpeg_valid:d.jpeg_valid,
      jpeg_bytes:d.jpeg_bytes,stream_cleanup_status:d.stream_cleanup_status,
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
  if(setupStatuses.indexOf(d.status)>=0)return;
  var hosts=/^(?:[a-z0-9-]+\.)*livestreaming\.io\.mi\.com$/;
  var contentTypes=['MPEGURL','TEXT','OTHER','MISSING'];
  var errors=[null,'TLS_ERROR','TIMEOUT','HTTP_PROTOCOL_ERROR','NETWORK_ERROR'];
  var cleanup=['NOT_NEEDED','STOP_CONFIRMED','STOP_REJECTED','STOP_FAILED'];
  var ffmpeg=['NOT_RUN','JPEG_DECODED','UPSTREAM_RATE_LIMIT','UPSTREAM_ACCESS_REJECTED','UPSTREAM_NOT_FOUND',
    'UPSTREAM_UNAVAILABLE','UPSTREAM_TIMEOUT','UPSTREAM_CONNECTION_FAILED','PROTOCOL_BLOCKED',
    'STREAM_FORMAT_INVALID','STREAM_PROBE_FAILED','FFMPEG_NONZERO_EXIT','DECODER_TIMEOUT',
    'DECODER_START_FAILED','EMPTY_FRAME','JPEG_INVALID','FFMPEG_FAILED'];
  function elapsed(v){return Number.isInteger(v)&&v>=0&&v<=60000;}
  if(d.status!=='HLS_TRANSPORT_DIAGNOSTIC_COMPLETE'||d.profile!==j.profile||
     !(d.host===null||(typeof d.host==='string'&&hosts.test(d.host)))||
     !(d.https_status===null||(Number.isInteger(d.https_status)&&d.https_status>=100&&d.https_status<=599))||
     contentTypes.indexOf(d.https_content_type)<0||
     !(d.https_elapsed_ms===null||elapsed(d.https_elapsed_ms))||
     typeof d.playlist_valid!=='boolean'||!Number.isInteger(d.playlist_bytes_read)||
     d.playlist_bytes_read<0||d.playlist_bytes_read>262145||errors.indexOf(d.https_error)<0||
     ffmpeg.indexOf(d.ffmpeg_status)<0||!(d.ffmpeg_elapsed_ms===null||elapsed(d.ffmpeg_elapsed_ms))||
     typeof d.jpeg_valid!=='boolean'||!Number.isInteger(d.jpeg_bytes)||d.jpeg_bytes<0||d.jpeg_bytes>1000000)
    throw Error('HLS_TRANSPORT_RESPONSE_INVALID');
  if(cleanup.indexOf(d.stream_cleanup_status)<0)throw Error('HLS_TRANSPORT_RESPONSE_INVALID');
}
