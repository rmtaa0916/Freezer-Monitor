const fs=require('fs'),vm=require('vm'),crypto=require('crypto'),assert=require('assert/strict');
const code=fs.readFileSync(__dirname+'/freezer_hls_transport_f06.gs','utf8')+'\n'+fs.readFileSync(__dirname+'/freezer_private_snapshot_f08.gs','utf8');
const KEY='FREEZER_PRIVATE_SNAPSHOT_F08_JOURNAL',TOKEN='a'.repeat(64),RID='00000000-0000-4000-8000-000000000001';
const JPEG=Buffer.from([255,216,1,2,255,217]),HASH=crypto.createHash('sha256').update(JPEG).digest('hex');
function fixture(change=()=>{}){
  const state={props:{FREEZER_STAGING_API_TOKEN:TOKEN,FREEZER_EXPECTED_DEVICE_ID:'123',FREEZER_PANEL_ALIGNMENT_V1:'reference',FREEZER_PRIVATE_SNAPSHOT_F07_JOURNAL:JSON.stringify({version:1,state:'COMPLETE_NO_IMAGE'})},calls:[],files:[],writes:[],logs:[]};
  const file={getSharingAccess:()=>state.share||'private',getEditors:()=>[],getViewers:()=>[],getId:()=>'private-file-0001',
    setTrashed:v=>state.trashed=v,getBlob:()=>({getBytes:()=>Array.from(state.replacement||JPEG)})};
  const ctx=vm.createContext({Date,console:{log:x=>state.logs.push(x)},
    LockService:{getScriptLock:()=>({tryLock:()=>true,releaseLock:()=>{}})},
    PropertiesService:{getScriptProperties:()=>({getProperty:k=>state.props[k]??null,setProperty:(k,v)=>{state.props[k]=v;state.writes.push({k,v});}})},
    freezerVaultRead_:()=>({revision:1,envelope:'synthetic-sealed'}),
    Utilities:{getUuid:()=>RID,base64Decode:s=>Array.from(Buffer.from(s,'base64')),base64Encode:b=>Buffer.from(b).toString('base64'),
      DigestAlgorithm:{SHA_256:'sha256'},computeDigest:(_,b)=>Array.from(crypto.createHash('sha256').update(Buffer.from(b)).digest()),
      newBlob:(b,type,name)=>({b,type,name})},
    DriveApp:{Access:{PRIVATE:'private'},createFile:b=>{state.files.push(b);return file;},getFileById:()=>file},
    UrlFetchApp:{fetch:(url,opts)=>{
      state.calls.push({url,opts});if(state.fail)throw Error('synthetic-network-error');
      const body=JSON.parse(opts.payload);
      if(url.endsWith('alignment-reference')){
        const clock=new Date(Date.now()+8*3600000).toISOString().slice(0,19)+'+08:00';
        return {getResponseCode:()=>200,getContentText:()=>JSON.stringify({status:'ALIGNMENT_SAMPLE_INSPECTED',fingerprint:HASH.slice(0,16),monitoring_enabled:false,diagnostics:{alignment:{status:'ALIGNMENT_OK'},recognition:{status:'ADVISORY_CANDIDATE',validated:false,candidate:80},clock_candidate:clock}})};
      }
      const id=url.endsWith('receipt')?body.request_id:opts.headers['X-Freezer-Request-Id'];
      const t=Number(id.slice(0,13));
      const d={request_id:id,revision:1,status:'HLS_TRANSPORT_DIAGNOSTIC_COMPLETE',profile:2,host:'example.livestreaming.io.mi.com',
        https_status:200,https_content_type:'MPEGURL',https_elapsed_ms:20,playlist_valid:true,playlist_bytes_read:40,https_error:null,
        ffmpeg_status:'JPEG_DECODED',ffmpeg_elapsed_ms:100,jpeg_valid:true,jpeg_bytes:JPEG.length,stream_cleanup_status:'STOP_CONFIRMED',
        monitoring_enabled:false,fresh_frame_verified:false,reading:null,validated:false,
        provisioning:{provisioning_status:'EXPIRATION_UNVERIFIED',response_shape:'LEGACY_URL_ONLY',expiration_kind:'MISSING',expiration_state:'UNVERIFIED',expiration_remaining_s:null,receiver_present:false,stream_token_present:false},
        transport_classification:'PLAYLIST_AND_DECODER_OK_FRESHNESS_UNVERIFIED',
        snapshot_status:'PRIVATE_SNAPSHOT_READY',image_b64:JPEG.toString('base64'),image_sha256:HASH,fingerprint:HASH.slice(0,16),
        observed_dimensions:{width:640,height:360},request_started_ms:t,frame_decoded_ms:t};
      change(d,state);return {getResponseCode:()=>state.http||200,getContentText:()=>JSON.stringify(d)};
    }}});
  vm.runInContext(code,ctx);return {ctx,state,journal:()=>JSON.parse(state.props[KEY])};
}
let n=0;function check(name,fn){fn();n++;console.log('PASS '+name);}
check('one opted-in acquisition, exact private JPEG, no claims or sensitive journal data',()=>{
  const f=fixture();assert.equal(f.ctx.freezerPrivateSnapshotPreflightF08().journal,'ABSENT');
  const r=f.ctx.freezerPrivateSnapshotF08();assert.equal(r.state,'COMPLETE');assert.equal(r.validated,false);
  assert.equal(r.fresh_frame_verified,false);assert.equal(f.state.files.length,1);assert.equal(f.state.calls.length,1);
  assert.equal(JSON.parse(f.state.calls[0].opts.payload).include_snapshot,true);
  for(const s of [TOKEN,'synthetic-sealed',JPEG.toString('base64')])assert(!JSON.stringify(f.state.writes).includes(s)&&!f.state.logs.join('').includes(s));
  assert.throws(()=>f.ctx.freezerPrivateSnapshotF08(),/ALREADY_STARTED/);assert.equal(f.state.calls.length,1);
});
check('receipt-only recovery never starts a new stream',()=>{
  const f=fixture();f.state.fail=true;assert.throws(()=>f.ctx.freezerPrivateSnapshotF08(),/NETWORK_UNCERTAIN/);
  assert.equal(f.journal().state,'DISPATCHED');f.state.fail=false;f.ctx.freezerPrivateSnapshotReceiptF08();
  assert.equal(f.state.calls.length,2);assert(f.state.calls[1].url.endsWith('receipt'));assert.deepEqual(Object.keys(JSON.parse(f.state.calls[1].opts.payload)),['request_id']);
});
check('unknown receipt stays dispatched; never recapture',()=>{
  const f=fixture();f.state.fail=true;assert.throws(()=>f.ctx.freezerPrivateSnapshotF08(),/NETWORK_UNCERTAIN/);
  f.state.fail=false;f.state.http=404;assert.throws(()=>f.ctx.freezerPrivateSnapshotReceiptF08(),/HTTP_404/);
  assert.throws(()=>f.ctx.freezerPrivateSnapshotF08(),/ALREADY_STARTED/);
  assert.equal(f.state.files.length,0);assert.equal(f.journal().state,'DISPATCHED');
});
check('missing snapshot terminal no-image without replay',()=>{
  const f=fixture(d=>{d.snapshot_status='SNAPSHOT_UNAVAILABLE';delete d.image_b64;});
  assert.equal(f.ctx.freezerPrivateSnapshotF08().state,'COMPLETE_NO_IMAGE');
  assert.equal(f.state.files.length,0);assert.throws(()=>f.ctx.freezerPrivateSnapshotF08(),/ALREADY_STARTED/);
});
check('bad hash, dimensions, capture timing, cleanup, or freshness claims fail closed',()=>{
  for(const modify of [d=>d.image_sha256='0'.repeat(64),d=>d.observed_dimensions.width=1,d=>d.frame_decoded_ms=d.request_started_ms+121000,d=>d.stream_cleanup_status='STOP_FAILED',d=>d.fresh_frame_verified=true,d=>d.reading=-80]){
    const f=fixture(modify);assert.throws(()=>f.ctx.freezerPrivateSnapshotF08(),/INVALID/);assert.equal(f.state.files.length,0);
  }
});
check('non-private file trashed, no duplicate publication',()=>{
  const f=fixture();f.state.share='domain';assert.throws(()=>f.ctx.freezerPrivateSnapshotF08(),/FILE_NOT_PRIVATE/);assert.equal(f.state.trashed,true);
  assert.equal(f.journal().state,'PUBLISH_STARTED');assert.throws(()=>f.ctx.freezerPrivateSnapshotReceiptF08(),/LOOKUP_NOT_ADMITTED/);
  assert.equal(f.state.files.length,1);assert.equal(f.state.calls.length,1);
});
check('saved frame inspection uses only alignment endpoint and returns advisory candidate',()=>{
  const f=fixture();f.ctx.freezerPrivateSnapshotF08();
  const before=JSON.stringify(f.state.writes),r=f.ctx.freezerPrivateSnapshotInspectF08();
  assert.equal(r.temperature_magnitude_candidate,80);assert.equal(r.reading,null);
  assert.equal(r.validated,false);assert.equal(r.fresh_frame_verified,false);assert.equal(r.human_review_required,true);
  assert(f.state.calls[1].url.endsWith('alignment-reference'));assert.equal(JSON.stringify(f.state.writes),before);
});
check('changed file bytes or sharing prevent even saved-frame inspection',()=>{
  for(const change of [s=>s.replacement=Buffer.from([255,216,3,4,255,217]),s=>s.share='domain']){
    const f=fixture();f.ctx.freezerPrivateSnapshotF08();change(f.state);assert.throws(()=>f.ctx.freezerPrivateSnapshotInspectF08(),/HASH_MISMATCH|FILE_NOT_PRIVATE/);
    assert.equal(f.state.calls.length,1);
  }
});
check('prior F07 journal required and never modified',()=>{
  for(const prior of [null,JSON.stringify({version:1,state:'DISPATCHED'}),JSON.stringify({version:1,state:'COMPLETE'})]){
    const f=fixture();f.state.props.FREEZER_PRIVATE_SNAPSHOT_F07_JOURNAL=prior;
    assert.throws(()=>f.ctx.freezerPrivateSnapshotF08(),/F08_PRIOR_JOURNAL_UNVERIFIED/);
    assert.equal(f.state.calls.length,0);assert.equal(f.state.writes.length,0);
  }
  const f=fixture(),prior=f.state.props.FREEZER_PRIVATE_SNAPSHOT_F07_JOURNAL;
  f.ctx.freezerPrivateSnapshotF08();
  assert.equal(f.state.props.FREEZER_PRIVATE_SNAPSHOT_F07_JOURNAL,prior);
  assert(f.state.writes.every(w=>w.k===KEY));
});
check('additional F08 readiness telemetry remains compatible with F06 validation',()=>{
  const f=fixture(d=>{d.playlist_readiness_attempts=2;d.playlist_first_https_status=404;d.playlist_readiness_elapsed_ms=1800;});
  assert.equal(f.ctx.freezerPrivateSnapshotF08().state,'COMPLETE');
});
console.log('TOTAL '+n+' PASS');
