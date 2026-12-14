const fs=require('fs'),vm=require('vm'),assert=require('assert/strict');
const code=fs.readFileSync(__dirname+'/freezer_hls_transport_f06.gs','utf8');
const KEY='FREEZER_HLS_TRANSPORT_F06_JOURNAL';
const TOKEN='a'.repeat(64),VAULT='synthetic-sealed-vault';
const prov=(extra={})=>({provisioning_status:'READY',response_shape:'POSITIONAL',
  expiration_kind:'UNIX_MILLISECONDS',expiration_state:'READY',expiration_remaining_s:90,
  receiver_present:true,stream_token_present:true,...extra});
function fixture(change=()=>{}){
  const state={props:{FREEZER_STAGING_API_TOKEN:TOKEN,FREEZER_EXPECTED_DEVICE_ID:'123'},calls:[],writes:[],logs:[],unlocks:0};
  const ctx=vm.createContext({Date,console:{log:x=>state.logs.push(x)},
    LockService:{getScriptLock:()=>({tryLock:()=>true,releaseLock:()=>state.unlocks++})},
    PropertiesService:{getScriptProperties:()=>({getProperty:k=>state.props[k]??null,
      setProperty:(k,v)=>{state.props[k]=v;state.writes.push({k,v});}})},
    freezerVaultRead_:()=>({revision:3,envelope:VAULT}),
    Utilities:{getUuid:()=>'00000000-0000-4000-8000-000000000001'},
    UrlFetchApp:{fetch:(url,opts)=>{
      state.calls.push({url,opts});if(state.fail)throw Error('private network message');
      const lookup=url.endsWith('receipt'),body=JSON.parse(opts.payload);
      const d={status:'HLS_TRANSPORT_DIAGNOSTIC_COMPLETE',request_id:lookup?body.request_id:opts.headers['X-Freezer-Request-Id'],
        revision:3,profile:2,host:'example.livestreaming.io.mi.com',https_status:404,https_content_type:'TEXT',
        https_elapsed_ms:390,playlist_valid:false,playlist_bytes_read:20,https_error:null,
        ffmpeg_status:'UPSTREAM_NOT_FOUND',ffmpeg_elapsed_ms:1342,jpeg_valid:false,jpeg_bytes:0,stream_cleanup_status:'STOP_CONFIRMED',
        monitoring_enabled:false,fresh_frame_verified:false,reading:null,validated:false,
        provisioning:prov(),transport_classification:'UPSTREAM_PLAYLIST_404_FRESH_PROVISIONING'};
      change(d,state);return {getResponseCode:()=>state.http||200,getContentText:()=>JSON.stringify(d)};
    }}
  });
  vm.runInContext(code,ctx);return {ctx,state,journal:()=>JSON.parse(state.props[KEY])};
}
function setup(d){
  Object.assign(d,{status:'STREAM_ACTION_REJECTED',host:null,https_status:null,https_content_type:'MISSING',
    https_elapsed_ms:null,playlist_bytes_read:0,ffmpeg_status:'NOT_RUN',ffmpeg_elapsed_ms:null});
}
let n=0;function check(name,fn){fn();n++;console.log('PASS '+name);}
function rejects(change,pattern=/HLS_TRANSPORT_(?:PROVISIONING|RESPONSE)_INVALID/){
  const f=fixture(change);assert.throws(()=>f.ctx.freezerHlsTransportDiagnosticF06(),pattern);
  assert.equal(f.journal().state,'DISPATCHED');assert.equal(f.state.calls.length,1);assert.equal(f.state.unlocks,1);
  assert.throws(()=>f.ctx.freezerHlsTransportDiagnosticF06(),/ALREADY_STARTED/);assert.equal(f.state.calls.length,1);
}
check('fresh 404 metadata retained, no extra dispatch or sensitive fields',()=>{
  const f=fixture(d=>{d.untrusted_extension='synthetic-private-value';});
  f.ctx.freezerHlsTransportDiagnosticF06();
  assert.equal(f.journal().state,'COMPLETE');assert.deepEqual(f.journal().result.provisioning,prov());
  assert.equal(f.journal().result.transport_classification,'UPSTREAM_PLAYLIST_404_FRESH_PROVISIONING');
  assert.equal(f.state.calls.length,1);assert.equal(f.state.calls[0].opts.followRedirects,false);
  for(const secret of [TOKEN,VAULT,'synthetic-private-value'])assert(!JSON.stringify(f.state.writes).includes(secret)&&!f.state.logs.join('').includes(secret));
  assert.throws(()=>f.ctx.freezerHlsTransportDiagnosticF06(),/ALREADY_STARTED/);
  assert.equal(f.state.calls.length,1);
});
check('expired provisioning failure is journaled with no success claim',()=>{
  const f=fixture(d=>{setup(d);d.provisioning=prov({provisioning_status:'STREAM_EXPIRATION_GUARD',expiration_state:'EXPIRED',expiration_remaining_s:0});d.transport_classification='PROVISIONING_REJECTED';});
  f.ctx.freezerHlsTransportDiagnosticF06();assert.equal(f.journal().result.provisioning.expiration_state,'EXPIRED');
  assert.equal(f.journal().result.fresh_frame_verified,false);
});
check('legacy receipts marked metadata unavailable',()=>{
  const f=fixture(d=>{delete d.provisioning;delete d.transport_classification;});
  f.ctx.freezerHlsTransportDiagnosticF06();assert.equal(f.journal().result.provisioning,null);assert.equal(f.journal().result.transport_classification,'LEGACY_METADATA_UNAVAILABLE');
});
check('unknown expiry is not marked fresh',()=>{
  const f=fixture(d=>{d.provisioning=prov({provisioning_status:'EXPIRATION_UNVERIFIED',response_shape:'LEGACY_URL_ONLY',expiration_kind:'MISSING',expiration_state:'UNVERIFIED',expiration_remaining_s:null,receiver_present:false,stream_token_present:false});d.transport_classification='UPSTREAM_PLAYLIST_404_EXPIRATION_UNVERIFIED';});
  f.ctx.freezerHlsTransportDiagnosticF06();assert.equal(f.journal().result.provisioning.expiration_remaining_s,null);
});
check('preflight failure with no provisioning is retained',()=>{
  const f=fixture(d=>{setup(d);d.status='TARGET_OFFLINE';d.provisioning=null;d.transport_classification='NOT_RUN';d.stream_cleanup_status='NOT_NEEDED';});
  f.ctx.freezerHlsTransportDiagnosticF06();assert.equal(f.journal().result.transport_classification,'NOT_RUN');
});
check('ambiguous request lookup preserves metadata and cannot recapture',()=>{
  const f=fixture();f.state.fail=true;assert.throws(()=>f.ctx.freezerHlsTransportDiagnosticF06(),/NETWORK_UNCERTAIN/);
  const id=f.journal().request_id;f.state.fail=false;f.ctx.freezerHlsTransportDiagnosticReceiptF06();
  assert.equal(f.state.calls.length,2);assert(f.state.calls[1].url.endsWith('hls-transport-receipt'));
  assert.deepEqual(JSON.parse(f.state.calls[1].opts.payload),{request_id:id});
  assert.equal(f.journal().result.provisioning.expiration_remaining_s,90);
  assert.throws(()=>f.ctx.freezerHlsTransportDiagnosticReceiptF06(),/JOURNAL_INVALID/);assert.equal(f.state.calls.length,2);
});
check('404 receipt lookup never redispatches',()=>{
  const f=fixture();f.state.fail=true;assert.throws(()=>f.ctx.freezerHlsTransportDiagnosticF06(),/NETWORK_UNCERTAIN/);
  f.state.fail=false;f.state.http=404;assert.throws(()=>f.ctx.freezerHlsTransportDiagnosticReceiptF06(),/HLS_TRANSPORT_HTTP_404/);
  assert.equal(f.journal().state,'DISPATCHED');assert.equal(f.state.calls.length,2);
  assert.throws(()=>f.ctx.freezerHlsTransportDiagnosticF06(),/ALREADY_STARTED/);
});
check('partial new schema rejected',()=>rejects(d=>delete d.transport_classification));
check('raw secrets and unexpected nested fields rejected',()=>{
  for(const k of ['stream_token','receiver_id','url'])rejects(d=>{d.provisioning[k]='synthetic-secret';});
});
check('invalid expiration type/range/state rejected',()=>{
  for(const val of [true,'90',0,10,3601,null])rejects(d=>d.provisioning.expiration_remaining_s=val);
  rejects(d=>d.provisioning.expiration_kind='MISSING');rejects(d=>d.provisioning.expiration_state='EXPIRED');
});
check('classification must agree with transport and expiry',()=>{
  rejects(d=>d.transport_classification='TRANSPORT_UNRESOLVED');rejects(d=>d.https_status=200);
  rejects(d=>{d.provisioning=null;d.transport_classification='NOT_RUN';});
});
check('wrong request binding or freshness claims rejected',()=>{
  for(const change of [d=>d.request_id='wrong',d=>d.revision=4,d=>d.profile=1,d=>d.validated=true,d=>d.fresh_frame_verified=true,d=>d.monitoring_enabled=true,d=>d.reading=-80])rejects(change);
});
check('setup failure cannot bypass field validation',()=>{
  rejects(d=>{setup(d);d.provisioning=null;d.transport_classification='NOT_RUN';d.host='https://private.invalid/?secret=1';});
  rejects(d=>{setup(d);d.provisioning=null;d.transport_classification='NOT_RUN';d.jpeg_bytes=1;});
});
check('successful decode does not claim verified freshness',()=>{
  const f=fixture(d=>{d.https_status=200;d.playlist_valid=true;d.ffmpeg_status='JPEG_DECODED';d.jpeg_valid=true;d.jpeg_bytes=6;d.transport_classification='PLAYLIST_AND_DECODER_OK_FRESHNESS_UNVERIFIED';});
  f.ctx.freezerHlsTransportDiagnosticF06();assert.equal(f.journal().result.fresh_frame_verified,false);assert.equal(f.journal().result.reading,null);
});
check('read-only preflight returns journal state without network or mutation',()=>{
  const f=fixture();assert.equal(f.ctx.freezerHlsTransportPreflightF06().journal,'ABSENT');
  for(const state of ['PENDING','DISPATCHED','COMPLETE']){
    f.state.props[KEY]=JSON.stringify({version:1,state});
    assert.equal(f.ctx.freezerHlsTransportPreflightF06().journal,state);
  }
  f.state.props[KEY]='invalid';
  assert.equal(f.ctx.freezerHlsTransportPreflightF06().journal,'INVALID');
  assert.equal(f.state.calls.length,0);assert.equal(f.state.writes.length,0);assert.equal(f.state.logs.length,0);
});
console.log('TOTAL '+n+' PASS');
