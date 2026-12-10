const fs=require('fs'),vm=require('vm'),crypto=require('crypto'),assert=require('assert/strict');
const code=fs.readFileSync(__dirname+'/freezer_source_canary_h05.gs','utf8');
function jpeg(w,h){return Buffer.from([255,216,255,192,0,11,8,h>>8,h&255,w>>8,w&255,1,1,17,0,255,218,0,8,1,1,0,0,63,0,1,255,217]);}
function fixture(change=()=>{}){
  const state={properties:{FREEZER_STAGING_API_TOKEN:'a'.repeat(64),FREEZER_EXPECTED_DEVICE_ID:'123'},calls:[],files:[],logs:[],unlocks:0,fail:false};

  let uid=0;
  const ctx=vm.createContext({console:{log:s=>state.logs.push(s)},Date,
    LockService:{getScriptLock:()=>({tryLock:()=>true,releaseLock:()=>state.unlocks++})},
    PropertiesService:{getScriptProperties:()=>({getProperty:k=>state.properties[k]??null,setProperty:(k,v)=>{state.properties[k]=v;}})},
    freezerVaultRead_:()=>({revision:3,envelope:'private-sealed-vault'}),
    Utilities:{getUuid:()=>`00000000-0000-4000-8000-${String(++uid).padStart(12,'0')}`,
      DigestAlgorithm:{SHA_256:'sha256'},base64Decode:s=>Array.from(Buffer.from(s,'base64')),
      computeDigest:(_,b)=>Array.from(crypto.createHash('sha256').update(Buffer.from(b)).digest()),newBlob:(b,type,name)=>({b,type,name})},
    DriveApp:{Access:{PRIVATE:'private'},createFile:blob=>{state.files.push(blob);return {getId:()=>`private-file-${state.files.length}`,getSharingAccess:()=>state.sharing||'private',getEditors:()=>[],getViewers:()=>[],setTrashed:value=>state.trashed=value};}},
    UrlFetchApp:{fetch:(url,options)=>{
      state.calls.push({url,options});if(state.fail)throw Error('private error');
      const body=JSON.parse(options.payload),lookup=url.endsWith('receipt');
      const sample=lookup?JSON.parse(state.properties.FREEZER_SOURCE_CANARY_H05_JOURNAL).samples.find(x=>x.request_id===body.request_id):null;
      const attribute=lookup?sample.attribute:body.video_attribute;
      const raw=jpeg(attribute===1?1920:640,attribute===1?1080:360),hash=crypto.createHash('sha256').update(raw).digest('hex');
      const result={status:'SOURCE_QUALITY_SAMPLE_READY',purpose:'manual_source_quality_only',revision:3,
        request_id:lookup?body.request_id:options.headers['X-Freezer-Request-Id'],requested_video_attribute:attribute,
        reading:null,validated:false,monitoring_enabled:false,fresh_frame_verified:false,
        observed_dimensions:attribute===1?{width:1920,height:1080}:{width:640,height:360},
        jpeg_bytes:raw.length,image_b64:raw.toString('base64'),image_sha256:hash,fingerprint:hash.slice(0,16)};
      change(result,state);
      return {getResponseCode:()=>state.http||200,getContentText:()=>JSON.stringify(result)};
    }}
  });
  vm.runInContext(code,ctx);return {state,ctx};
}
let count=0;function check(name,test){test();count++;console.log('PASS',name);}
check('preflight only checks configured credential presence, without export or mutations',()=>{
  const {state,ctx}=fixture();ctx.freezerSourceQualityPreflightH05();
  assert.equal(state.logs.join(''),'SOURCE_CANARY_CLIENT_READY true');assert.equal(state.calls.length,0);assert.equal(state.files.length,0);
  assert.equal(state.properties.FREEZER_SOURCE_CANARY_H05_JOURNAL,undefined);
});
check('two approved profiles and private evidence without alert/rolling snapshot calls',()=>{
  const {state,ctx}=fixture();ctx.freezerSourceQualityCanaryH05();
  assert.deepEqual(state.calls.map(x=>JSON.parse(x.options.payload).video_attribute),[2,1]);assert.equal(state.files.length,2);
  assert(state.calls.every(x=>x.options.followRedirects===false&&x.options.validateHttpsCertificates===true));
  assert(!state.logs.join('').includes('private-sealed-vault'));assert(!state.logs.join('').includes('a'.repeat(64)));
  assert.equal(state.unlocks,1);
});
check('repeating manual execution cannot recapture',()=>{
  const {state,ctx}=fixture();ctx.freezerSourceQualityCanaryH05();
  assert.throws(()=>ctx.freezerSourceQualityCanaryH05(),/ALREADY_STARTED/);assert.equal(state.calls.length,2);
});
check('network ambiguity stops acquisition and lookup never captures pending profile',()=>{
  const {state,ctx}=fixture();state.fail=true;
  assert.throws(()=>ctx.freezerSourceQualityCanaryH05(),/NETWORK_UNCERTAIN/);assert.equal(state.calls.length,1);
  state.fail=false;ctx.freezerSourceQualityReceiptH05();
  assert.equal(state.calls.length,2);assert(state.calls[1].url.endsWith('source-quality-receipt'));
  assert.deepEqual(Object.keys(JSON.parse(state.calls[1].options.payload)),['request_id']);assert.equal(state.files.length,1);
  const j=JSON.parse(state.properties.FREEZER_SOURCE_CANARY_H05_JOURNAL);assert.equal(j.samples[1].state,'PENDING');
});
check('incorrect hash stops before image publication and second acquisition',()=>{
  const {state,ctx}=fixture(r=>r.image_sha256='0'.repeat(64));
  assert.throws(()=>ctx.freezerSourceQualityCanaryH05(),/HASH_MISMATCH/);assert.equal(state.calls.length,1);assert.equal(state.files.length,0);
});
check('a reading or wrong request binding is rejected',()=>{
  for(const change of [r=>r.reading=-82,r=>r.validated=true,r=>r.request_id='wrong',r=>r.requested_video_attribute=1]){
    const {state,ctx}=fixture(change);assert.throws(()=>ctx.freezerSourceQualityCanaryH05(),/RESPONSE_INVALID/);assert.equal(state.files.length,0);
  }
});
check('unknown native dimensions are rejected',()=>{
  const {state,ctx}=fixture(r=>r.observed_dimensions={width:1024,height:768});
  assert.throws(()=>ctx.freezerSourceQualityCanaryH05(),/DIMENSIONS_INVALID/);assert.equal(state.files.length,0);
});
check('uncertain file publication cannot duplicate a private image on lookup',()=>{
  const {state,ctx}=fixture();state.sharing='domain';
  assert.throws(()=>ctx.freezerSourceQualityCanaryH05(),/IMAGE_NOT_PRIVATE/);
  assert.equal(state.trashed,true);
  assert.throws(()=>ctx.freezerSourceQualityReceiptH05(),/PUBLICATION_UNCERTAIN/);assert.equal(state.files.length,1);assert.equal(state.calls.length,1);
});
check('bound upstream 404 is explicit, stops the second profile and receipt never recaptures',()=>{
  const {state,ctx}=fixture(r=>{
    for(const k of Object.keys(r))if(!['request_id','revision','monitoring_enabled','fresh_frame_verified'].includes(k))delete r[k];
    r.status='FRAME_DECODE_FAILED';r.decoder_reason='UPSTREAM_NOT_FOUND';
  });
  assert.throws(()=>ctx.freezerSourceQualityCanaryH05(),/CAPTURE_FRAME_DECODE_FAILED_UPSTREAM_NOT_FOUND/);
  assert.equal(state.calls.length,1);assert.equal(state.files.length,0);
  assert.throws(()=>ctx.freezerSourceQualityReceiptH05(),/UPSTREAM_NOT_FOUND/);
  assert.equal(state.calls.length,2);assert(state.calls[1].url.endsWith('source-quality-receipt'));
  assert.equal(JSON.parse(state.properties.FREEZER_SOURCE_CANARY_H05_JOURNAL).samples[1].state,'PENDING');
});
check('failure diagnostics reject wrong binding and never echo untrusted decoder text',()=>{
  for(const wrong of [false,true]){
    const {state,ctx}=fixture(r=>{
      delete r.image_b64;r.status='FRAME_DECODE_FAILED';r.decoder_reason='https://private.invalid/signed?token=secret';
      if(wrong)r.request_id='wrong';
    });
    assert.throws(()=>ctx.freezerSourceQualityCanaryH05(),wrong?/RESPONSE_INVALID/:/CAPTURE_FRAME_DECODE_FAILED$/);
    assert(!state.logs.join('').includes('secret'));assert.equal(state.calls.length,1);assert.equal(state.files.length,0);
  }
});
check('H05 preserves the closed F06 journal and uses distinct fresh identities',()=>{
  const {state,ctx}=fixture();
  const old='retained-closed-F06-journal';state.properties.FREEZER_SOURCE_CANARY_F06_JOURNAL=old;
  ctx.freezerSourceQualityCanaryH05();
  assert.equal(state.properties.FREEZER_SOURCE_CANARY_F06_JOURNAL,old);
  const j=JSON.parse(state.properties.FREEZER_SOURCE_CANARY_H05_JOURNAL);
  assert.equal(new Set(j.samples.map(s=>s.request_id)).size,2);
  assert(j.samples.every(s=>/^\d{13}-[a-f0-9-]{36}$/.test(s.request_id)));
});

check('hash-valid image with mismatched claimed dimensions rejected before publication',()=>{
  const {state,ctx}=fixture(r=>r.observed_dimensions={width:1280,height:720});
  assert.throws(()=>ctx.freezerSourceQualityCanaryH05(),/JPEG_DIMENSIONS_MISMATCH/);assert.equal(state.files.length,0);assert.equal(state.calls.length,1);
});
check('hash-valid malformed header rejected',()=>{
  const {state,ctx}=fixture(r=>{const raw=Buffer.from([255,216,1,2,255,217]),hash=crypto.createHash('sha256').update(raw).digest('hex');Object.assign(r,{jpeg_bytes:raw.length,image_b64:raw.toString('base64'),image_sha256:hash,fingerprint:hash.slice(0,16)});});
  assert.throws(()=>ctx.freezerSourceQualityCanaryH05(),/JPEG_DIMENSIONS_MISMATCH/);assert.equal(state.files.length,0);
});
check('malformed recovered journals fail before network or file operations',()=>{
  for(const mutate of [j=>{j.samples[0].state='UNKNOWN';},j=>{j.samples[1].request_id=j.samples[0].request_id;},j=>{j.samples[1].state='DISPATCHED';},j=>{j.samples.reverse();},j=>{j.samples[0].private='unexpected';}]){
    const {state,ctx}=fixture();state.fail=true;assert.throws(()=>ctx.freezerSourceQualityCanaryH05(),/NETWORK_UNCERTAIN/);state.fail=false;
    const j=JSON.parse(state.properties.FREEZER_SOURCE_CANARY_H05_JOURNAL);mutate(j);state.properties.FREEZER_SOURCE_CANARY_H05_JOURNAL=JSON.stringify(j);
    assert.throws(()=>ctx.freezerSourceQualityReceiptH05(),/JOURNAL_INVALID/);assert.equal(state.calls.length,1);assert.equal(state.files.length,0);
  }
});
check('invalid JSON journal is normalized and never sent',()=>{
  const {state,ctx}=fixture();state.properties.FREEZER_SOURCE_CANARY_H05_JOURNAL='not json';
  assert.throws(()=>ctx.freezerSourceQualityReceiptH05(),/JOURNAL_INVALID/);assert.equal(state.calls.length,0);
});
check('bound evidence logs fixed fields and strips secrets',()=>{
  const {state,ctx}=fixture(r=>r.source_decode_retry={attempts:2,status:'RETRY_SUCCEEDED',attempt_details:[{attempt:1,failure_stage:'SEGMENT_404',outcome:'FAILED',elapsed_ms:50,input_dimensions:null,secret:'SECRET'},{attempt:2,failure_stage:'UNKNOWN',outcome:'DECODED',elapsed_ms:120,input_dimensions:{width:2560,height:1440}}]});
  ctx.freezerSourceQualityCanaryH05();assert(state.logs.join('').includes('SEGMENT_404'));assert(!state.logs.join('').includes('SECRET'));assert.equal(state.files.length,2);
});
check('inconsistent telemetry does not leak or become reading evidence',()=>{
  const {state,ctx}=fixture(r=>r.source_decode_retry={attempts:1,status:'RETRY_SUCCEEDED',attempt_details:[{failure_stage:'SECRET'}]});
  ctx.freezerSourceQualityCanaryH05();assert(state.logs.join('').includes('EVIDENCE_UNAVAILABLE'));assert(!state.logs.join('').includes('SECRET'));assert.equal(state.files.length,2);
});
check('old H02 journal preserved',()=>{
  const {state,ctx}=fixture();state.properties.FREEZER_SOURCE_CANARY_H02_JOURNAL='retained-old-H02';ctx.freezerSourceQualityCanaryH05();assert.equal(state.properties.FREEZER_SOURCE_CANARY_H02_JOURNAL,'retained-old-H02');
});
check('completed recovery is idempotent and makes no extra requests',()=>{
  const {state,ctx}=fixture();ctx.freezerSourceQualityCanaryH05();ctx.freezerSourceQualityReceiptH05();assert.equal(state.calls.length,2);assert.equal(state.files.length,2);
});

check('dimension metadata stored and logged using validated width and height only',()=>{
  const {state,ctx}=fixture(r=>r.observed_dimensions.extra='SECRET_NOT_FOR_LOGS');
  ctx.freezerSourceQualityCanaryH05();
  assert(!state.logs.join('').includes('SECRET_NOT_FOR_LOGS'));
  const j=JSON.parse(state.properties.FREEZER_SOURCE_CANARY_H05_JOURNAL);
  assert(j.samples.every(s=>Object.keys(s.dimensions).sort().join(',')==='height,width'));
  ctx.freezerSourceQualityReceiptH05();
  assert.equal(state.calls.length,2);assert.equal(state.files.length,2);
});
console.log('TOTAL',count,'PASS');
