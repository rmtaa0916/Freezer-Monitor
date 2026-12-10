// Temporary manual client. No deployment, trigger, alert or calibration-file update.
function freezerSourceQualityPreflightH05(){
  var p=PropertiesService.getScriptProperties(),s=freezerVaultRead_();
  var ready=/^[a-f0-9]{64}$/.test(p.getProperty('FREEZER_STAGING_API_TOKEN')||'')&&
    /^[0-9]{1,24}$/.test(p.getProperty('FREEZER_EXPECTED_DEVICE_ID')||'')&&s.revision>0&&typeof s.envelope==='string';
  console.log('SOURCE_CANARY_CLIENT_READY '+ready);
  if(!ready)throw Error('SOURCE_CANARY_CONFIG_REQUIRED');
}
function freezerSourceQualityCanaryH05(){freezerSourceH05_(false);}
function freezerSourceQualityReceiptH05(){freezerSourceH05_(true);}
function freezerSourceH05_(lookup){
  var lock=LockService.getScriptLock();
  if(!lock.tryLock(10000))throw Error('SOURCE_CANARY_BUSY');
  try{
    var p=PropertiesService.getScriptProperties(),key='FREEZER_SOURCE_CANARY_H05_JOURNAL';
    var token=p.getProperty('FREEZER_STAGING_API_TOKEN'),did=p.getProperty('FREEZER_EXPECTED_DEVICE_ID');
    if(!/^[a-f0-9]{64}$/.test(token||'')||!/^[0-9]{1,24}$/.test(did||''))throw Error('SOURCE_CANARY_CONFIG_REQUIRED');
    var old=p.getProperty(key),j,s;
    if(lookup){
      if(!old)throw Error('SOURCE_CANARY_JOURNAL_MISSING');
      try{j=JSON.parse(old);}catch(e){throw Error('SOURCE_CANARY_JOURNAL_INVALID');}
      if(!freezerSourceJournalValidH05_(j))throw Error('SOURCE_CANARY_JOURNAL_INVALID');
    }else{
      if(old!==null)throw Error('SOURCE_CANARY_ALREADY_STARTED_USE_RECEIPT');
      s=freezerVaultRead_();
      if(!Number.isInteger(s.revision)||s.revision<1||typeof s.envelope!=='string')throw Error('SOURCE_CANARY_VAULT_REQUIRED');
      j={version:1,revision:s.revision,samples:[2,1].map(function(a){return {attribute:a,state:'PENDING',request_id:String(Date.now())+'-'+Utilities.getUuid().toLowerCase()};})};
      if(!freezerSourceJournalValidH05_(j))throw Error('SOURCE_CANARY_JOURNAL_INVALID');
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
      freezerSourceFailureH05_(d,sample,j.revision);
      var b=freezerSourceBytesH05_(d,sample,j.revision);
      freezerSourceLogEvidenceH05_(d,sample);
      sample.state='PUBLISH_STARTED';p.setProperty(key,JSON.stringify(j));
      var name='Coldwatch-source-H05-profile-'+sample.attribute+'-'+sample.request_id+'.jpg';
      var file=DriveApp.createFile(Utilities.newBlob(b,'image/jpeg',name));
      if(file.getSharingAccess()!==DriveApp.Access.PRIVATE||file.getEditors().length||file.getViewers().length){
        file.setTrashed(true);throw Error('SOURCE_CANARY_IMAGE_NOT_PRIVATE');
      }
      sample.state='COMPLETE';sample.file_id=file.getId();sample.sha256=d.image_sha256;sample.dimensions={width:d.observed_dimensions.width,height:d.observed_dimensions.height};
      p.setProperty(key,JSON.stringify(j));
      console.log('SOURCE_CANARY_IMAGE '+JSON.stringify({profile:sample.attribute,file_id:sample.file_id,sha256:sample.sha256,dimensions:sample.dimensions,validated:false}));
    });
    console.log('SOURCE_CANARY_SUMMARY '+JSON.stringify(j));
  }finally{lock.releaseLock();}
}
function freezerSourceFailureH05_(d,sample,revision){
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
  freezerSourceLogEvidenceH05_(d,sample);
  console.log('SOURCE_CANARY_CAPTURE_FAILED '+JSON.stringify({profile:sample.attribute,status:d.status,decoder_reason:reason}));
  throw Error('SOURCE_CANARY_CAPTURE_'+d.status+(reason?'_'+reason:''));
}
function freezerSourceBytesH05_(d,sample,revision){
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
  var actual=freezerSourceJpegDimensionsH05_(b);
  if(!actual||actual.width!==dims.width||actual.height!==dims.height)throw Error('SOURCE_CANARY_JPEG_DIMENSIONS_MISMATCH');
  return b;
}


function freezerSourceJpegDimensionsH05_(bytes) {
  if (!bytes || !Number.isInteger(bytes.length) || bytes.length<4 || bytes.length>1000000) return null;
  var n=bytes.length, at=function(i){return bytes[i]&255;};
  if(at(0)!==255||at(1)!==216||at(n-2)!==255||at(n-1)!==217)return null;
  var i=2,found=null,segments=0;
  while(i<n-2&&segments++<256){
    if(at(i++)!==255)return null;
    while(i<n-2&&at(i)===255)i++;
    if(i>=n-2)return null;
    var marker=at(i++);
    if(marker===0||marker===216||marker===217||marker===1||(marker>=208&&marker<=215))return null;
    if(i+2>n-2)return null;
    var length=at(i)*256+at(i+1),end=i+length;
    if(length<2||end>n-2)return null;
    if([192,193,194,195,197,198,199,201,202,203,205,206,207].indexOf(marker)>=0){
      if(length<11||found)return null;
      var components=at(i+7),height=at(i+3)*256+at(i+4),width=at(i+5)*256+at(i+6);
      if(components<1||components>4||length!==8+3*components||!width||!height)return null;
      found={width:width,height:height};
    }
    if(marker===218){
      var scanComponents=at(i+2);
      if(!found||scanComponents<1||scanComponents>4||length!==6+2*scanComponents||end>=n-2)return null;
      return found; // header evidence only, not full pixel decoding
    }
    i=end;
  }
  return null;
}
function freezerSourceSafeEvidenceH05_(value) {
  if(!value||typeof value!=='object'||Array.isArray(value))return null;
  var states=['NOT_ATTEMPTED','DECODE_FAILED','WINDOW_CLOSED','RETRY_BUDGET_EXHAUSTED','FIRST_ATTEMPT_SUCCEEDED','RETRY_SUCCEEDED'];
  var stages=['UNKNOWN','PLAYLIST_404','SEGMENT_404','AMBIGUOUS'];
  if(!Number.isInteger(value.attempts)||value.attempts<0||value.attempts>2||states.indexOf(value.status)<0)return null;
  var admissible={NOT_ATTEMPTED:[0],DECODE_FAILED:[1,2],WINDOW_CLOSED:[0,1],RETRY_BUDGET_EXHAUSTED:[1],FIRST_ATTEMPT_SUCCEEDED:[1],RETRY_SUCCEEDED:[2]};
  if(admissible[value.status].indexOf(value.attempts)<0)return null;
  var out={attempts:value.attempts,status:value.status,attempt_details:[]};
  if(value.attempt_details===undefined)return out;
  if(!Array.isArray(value.attempt_details)||value.attempt_details.length!==value.attempts)return null;
  for(var i=0;i<value.attempt_details.length;i++){
    var d=value.attempt_details[i];
    if(!d||d.attempt!==i+1||stages.indexOf(d.failure_stage)<0||['FAILED','DECODED'].indexOf(d.outcome)<0||!Number.isInteger(d.elapsed_ms)||d.elapsed_ms<0||d.elapsed_ms>120000)return null;
    var expectDecoded=(value.status==='FIRST_ATTEMPT_SUCCEEDED'||value.status==='RETRY_SUCCEEDED')&&i===value.attempt_details.length-1;
    if((d.outcome==='DECODED')!==expectDecoded)return null;
    if(d.outcome==='DECODED'&&d.failure_stage!=='UNKNOWN')return null;
    var dims=null;
    if(d.input_dimensions!==null){
      var s=d.input_dimensions;
      if(!s||!Number.isInteger(s.width)||!Number.isInteger(s.height)||s.width<16||s.height<16||s.width>16384||s.height>16384||d.outcome!=='DECODED')return null;
      dims={width:s.width,height:s.height};
    }
    out.attempt_details.push({attempt:i+1,failure_stage:d.failure_stage,outcome:d.outcome,elapsed_ms:d.elapsed_ms,input_dimensions:dims});
  }
  return out;
}
function freezerSourceLogEvidenceH05_(d,sample){
  if(d.source_decode_retry===undefined)return;
  var e=freezerSourceSafeEvidenceH05_(d.source_decode_retry);
  if(e===null){console.log('SOURCE_CANARY_EVIDENCE_UNAVAILABLE');return;}
  console.log('SOURCE_CANARY_DECODER_EVIDENCE '+JSON.stringify({profile:sample.attribute,evidence:e}));
}
function freezerSourceJournalValidH05_(j){
  if(!j||Object.keys(j).sort().join(',')!=='revision,samples,version'||j.version!==1||!Number.isInteger(j.revision)||j.revision<1||!Array.isArray(j.samples)||j.samples.length!==2)return false;
  var allowed=['PENDING','DISPATCHED','PUBLISH_STARTED','COMPLETE'];
  for(var i=0;i<2;i++){
    var s=j.samples[i];
    if(!s||s.attribute!==2-i||allowed.indexOf(s.state)<0||typeof s.request_id!=='string'||!/^\d{13}-[a-f0-9]{8}-[a-f0-9]{4}-[a-f0-9]{4}-[a-f0-9]{4}-[a-f0-9]{12}$/.test(s.request_id))return false;
    if(s.state==='COMPLETE'){
      if(Object.keys(s).sort().join(',')!=='attribute,dimensions,file_id,request_id,sha256,state'||typeof s.file_id!=='string'||!/^[A-Za-z0-9_-]{1,128}$/.test(s.file_id)||typeof s.sha256!=='string'||!/^[a-f0-9]{64}$/.test(s.sha256))return false;
      var d=s.dimensions;
      if(!d||Object.keys(d).sort().join(',')!=='height,width'||!Number.isInteger(d.width)||!Number.isInteger(d.height)||['640x360','1280x720','1920x1080'].indexOf(d.width+'x'+d.height)<0)return false;
    }else if(Object.keys(s).sort().join(',')!=='attribute,request_id,state')return false;
  }
  if(j.samples[0].request_id===j.samples[1].request_id)return false;
  if(j.samples[0].state!=='COMPLETE'&&j.samples[1].state!=='PENDING')return false;
  return true;
}
