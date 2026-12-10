// Temporary manual client. No deployment, trigger, alert or calibration-file update.
function freezerSourceQualityPreflightH02(){
  var p=PropertiesService.getScriptProperties(),s=freezerVaultRead_();
  var ready=/^[a-f0-9]{64}$/.test(p.getProperty('FREEZER_STAGING_API_TOKEN')||'')&&
    /^[0-9]{1,24}$/.test(p.getProperty('FREEZER_EXPECTED_DEVICE_ID')||'')&&s.revision>0&&typeof s.envelope==='string';
  console.log('SOURCE_CANARY_CLIENT_READY '+ready);
  if(!ready)throw Error('SOURCE_CANARY_CONFIG_REQUIRED');
}
function freezerSourceQualityCanaryH02(){freezerSourceH02_(false);}
function freezerSourceQualityReceiptH02(){freezerSourceH02_(true);}
function freezerSourceH02_(lookup){
  var lock=LockService.getScriptLock();
  if(!lock.tryLock(10000))throw Error('SOURCE_CANARY_BUSY');
  try{
    var p=PropertiesService.getScriptProperties(),key='FREEZER_SOURCE_CANARY_H02_JOURNAL';
    var token=p.getProperty('FREEZER_STAGING_API_TOKEN'),did=p.getProperty('FREEZER_EXPECTED_DEVICE_ID');
    if(!/^[a-f0-9]{64}$/.test(token||'')||!/^[0-9]{1,24}$/.test(did||''))throw Error('SOURCE_CANARY_CONFIG_REQUIRED');
    var old=p.getProperty(key),j,s;
    if(lookup){
      if(!old)throw Error('SOURCE_CANARY_JOURNAL_MISSING');
      j=JSON.parse(old);
      if(j.version!==1||!Array.isArray(j.samples))throw Error('SOURCE_CANARY_JOURNAL_INVALID');
    }else{
      if(old!==null)throw Error('SOURCE_CANARY_ALREADY_STARTED_USE_RECEIPT');
      s=freezerVaultRead_();
      if(!Number.isInteger(s.revision)||s.revision<1||typeof s.envelope!=='string')throw Error('SOURCE_CANARY_VAULT_REQUIRED');
      j={version:1,revision:s.revision,samples:[2,1].map(function(a){return {attribute:a,state:'PENDING',request_id:String(Date.now())+'-'+Utilities.getUuid().toLowerCase()};})};
      p.setProperty(key,JSON.stringify(j));
    }
    j.samples.forEach(function(sample){
      if(sample.state==='COMPLETE'||(lookup&&sample.state==='PENDING'))return;
      if(sample.state==='PUBLISH_STARTED')throw Error('SOURCE_CANARY_IMAGE_PUBLICATION_UNCERTAIN');
      var body=lookup?{request_id:sample.request_id}:{revision:s.revision,envelope:s.envelope,expected_device_id:did,video_attribute:sample.attribute,intent:'compare-source-quality'};
      var options={method:'post',contentType:'application/json',headers:{Authorization:'Bearer '+token},payload:JSON.stringify(body),
                   followRedirects:false,validateHttpsCertificates:true,muteHttpExceptions:true};
      if(!lookup){
        if(sample.state!=='PENDING')throw Error('SOURCE_CANARY_NO_RECAPTURE');
        options.headers['X-Freezer-Request-Id']=sample.request_id;
        sample.state='DISPATCHED';p.setProperty(key,JSON.stringify(j));
      }
      console.log('SOURCE_CANARY_REQUEST profile='+sample.attribute+' id='+sample.request_id+' lookup='+lookup);
      var response;
      try{response=UrlFetchApp.fetch('https://freezer-monitor-staging.onrender.com/v1/camera/'+(lookup?'source-quality-receipt':'source-quality'),options);}
      catch(e){throw Error('SOURCE_CANARY_NETWORK_UNCERTAIN_USE_RECEIPT');}
      if(response.getResponseCode()!==200)throw Error('SOURCE_CANARY_HTTP_'+response.getResponseCode()+'_USE_RECEIPT');
      var raw=response.getContentText();if(raw.length>1400000)throw Error('SOURCE_CANARY_RESPONSE_LIMIT');
      var d;try{d=JSON.parse(raw);}catch(e){throw Error('SOURCE_CANARY_RESPONSE_INVALID');}
      freezerSourceFailureH02_(d,sample,j.revision);
      var b=freezerSourceBytesH02_(d,sample,j.revision);
      sample.state='PUBLISH_STARTED';p.setProperty(key,JSON.stringify(j));
      var name='Coldwatch-source-H02-profile-'+sample.attribute+'-'+sample.request_id+'.jpg';
      var file=DriveApp.createFile(Utilities.newBlob(b,'image/jpeg',name));
      if(file.getSharingAccess()!==DriveApp.Access.PRIVATE||file.getEditors().length||file.getViewers().length){
        file.setTrashed(true);throw Error('SOURCE_CANARY_IMAGE_NOT_PRIVATE');
      }
      sample.state='COMPLETE';sample.file_id=file.getId();sample.sha256=d.image_sha256;sample.dimensions=d.observed_dimensions;
      p.setProperty(key,JSON.stringify(j));
      console.log('SOURCE_CANARY_IMAGE '+JSON.stringify({profile:sample.attribute,file_id:sample.file_id,sha256:sample.sha256,dimensions:sample.dimensions,validated:false}));
    });
    console.log('SOURCE_CANARY_SUMMARY '+JSON.stringify(j));
  }finally{lock.releaseLock();}
}
function freezerSourceFailureH02_(d,sample,revision){
  var statuses=['CAPTURE_BUSY','FRAME_DECODE_FAILED','TARGET_IDENTITY_MISMATCH','TARGET_OFFLINE',
                'STREAM_ACTION_REJECTED','NO_HLS_ADDRESS','NO_UNIQUE_HLS_ADDRESS','CAPTURE_FAILED'];
  if(!d||statuses.indexOf(d.status)<0)return;
  if(d.request_id!==sample.request_id||d.revision!==revision||
     d.monitoring_enabled!==false||d.fresh_frame_verified!==false||
     Object.prototype.hasOwnProperty.call(d,'image_b64'))throw Error('SOURCE_CANARY_RESPONSE_INVALID');
  var reasons=['UPSTREAM_RATE_LIMIT','UPSTREAM_ACCESS_REJECTED','UPSTREAM_NOT_FOUND','UPSTREAM_UNAVAILABLE',
               'UPSTREAM_TIMEOUT','UPSTREAM_CONNECTION_FAILED','PROTOCOL_BLOCKED','STREAM_FORMAT_INVALID',
               'STREAM_PROBE_FAILED','FFMPEG_NONZERO_EXIT','DECODER_TIMEOUT','DECODER_START_FAILED',
               'EMPTY_FRAME','JPEG_INVALID','JPEG_DIMENSIONS_REJECTED','SOURCE_WINDOW_CLOSED'];
  var reason=d.status==='FRAME_DECODE_FAILED'&&reasons.indexOf(d.decoder_reason)>=0?d.decoder_reason:null;
  console.log('SOURCE_CANARY_CAPTURE_FAILED '+JSON.stringify({profile:sample.attribute,status:d.status,decoder_reason:reason}));
  throw Error('SOURCE_CANARY_CAPTURE_'+d.status+(reason?'_'+reason:''));
}
function freezerSourceBytesH02_(d,sample,revision){
  if(!d||d.status!=='SOURCE_QUALITY_SAMPLE_READY'||d.purpose!=='manual_source_quality_only'||
     d.request_id!==sample.request_id||d.revision!==revision||d.requested_video_attribute!==sample.attribute||
     d.reading!==null||d.validated!==false||d.monitoring_enabled!==false||d.fresh_frame_verified!==false||
     !/^[a-f0-9]{64}$/.test(d.image_sha256||'')||! /^[a-f0-9]{16}$/.test(d.fingerprint||'')||
     typeof d.image_b64!=='string'||d.image_b64.length>1333336||! /^[A-Za-z0-9+/]+={0,2}$/.test(d.image_b64)||
     !Number.isInteger(d.jpeg_bytes)||d.jpeg_bytes<4||d.jpeg_bytes>1000000)throw Error('SOURCE_CANARY_RESPONSE_INVALID');
  var dims=d.observed_dimensions;
  if(!dims||!Number.isInteger(dims.width)||!Number.isInteger(dims.height)||
     ['640x360','1280x720','1920x1080'].indexOf(dims.width+'x'+dims.height)<0)throw Error('SOURCE_CANARY_DIMENSIONS_INVALID');
  var b=Utilities.base64Decode(d.image_b64);
  if(b.length!==d.jpeg_bytes||(b[0]&255)!==255||(b[1]&255)!==216||(b[b.length-2]&255)!==255||(b[b.length-1]&255)!==217)throw Error('SOURCE_CANARY_JPEG_INVALID');
  var hash=Utilities.computeDigest(Utilities.DigestAlgorithm.SHA_256,b).map(function(x){return ('0'+(x&255).toString(16)).slice(-2);}).join('');
  if(hash!==d.image_sha256||hash.slice(0,16)!==d.fingerprint)throw Error('SOURCE_CANARY_HASH_MISMATCH');
  return b;
}
