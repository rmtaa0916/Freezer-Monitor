// Offline client tests: no real Apps Script services or camera.
const assert=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm'),path=require('node:path');
const source=fs.readFileSync(path.join(__dirname,'freezer_full_frame_f10.gs'),'utf8');
const hash='a'.repeat(64),other='b'.repeat(64),token='c'.repeat(64);
function fixture(){
  const calls=[],writes=[],refid='reference_file_123',calid='calibration_file_123';
  const j={version:1,state:'COMPLETE',image_sha256:hash,file_id:refid,jpeg_bytes:16,
    request_started_ms:Date.parse('2026-12-14T11:32:15+08:00'),frame_decoded_ms:Date.parse('2026-12-14T11:32:33+08:00')};
  const props={FREEZER_PANEL_ALIGNMENT_F09:'F09:AAAA',FREEZER_STAGING_API_TOKEN:token,
    FREEZER_CALIBRATION_FILE_ID:calid,FREEZER_PRIVATE_SNAPSHOT_F08_JOURNAL:JSON.stringify(j)};
  const state={calls,writes,props,j,private:true,originalHash:hash,originalProfile:'F10',valid:true};
  function file(id){
    return {isTrashed:()=>false,getMimeType:()=> 'image/jpeg',
      getBlob:()=>({getBytes:()=>Array(16).fill(id===refid?1:2)})};
  }
  const ctx=vm.createContext({LockService:{getScriptLock:()=>({tryLock:()=>true,releaseLock:()=>{}})},
    PropertiesService:{getScriptProperties:()=>({getProperty:k=>props[k]??null,setProperty:(...a)=>writes.push(a),setProperties:x=>writes.push(x)})},
    ScriptApp:{getProjectTriggers:()=>state.activeTrigger?[{getHandlerFunction:()=> 'freezerScheduledTrialTick'}]:[]},freezerReadTrialControl_:()=>state.activeTrial?{}:null,
    DriveApp:{getFileById:file},Utilities:{base64Encode:b=>Buffer.from(b).toString('base64')},
    freezerPrivateFileF08_:()=>state.private,
    freezerPrivateHashF08_:b=>b[0]===1?state.originalHash:other,
    UrlFetchApp:{fetch:(url,req)=>{
      calls.push({url,body:JSON.parse(req.payload)});
      const original=calls.length===1;
      const data={status:'ALIGNMENT_SAMPLE_INSPECTED',fingerprint:(original?hash:other).slice(0,16),monitoring_enabled:false,
        diagnostics:{reading:null,fresh_frame_verified:false,clock_candidate:'2026-12-14T11:32:23+08:00',
          alignment:{status:'ALIGNMENT_OK',profile:original?state.originalProfile:'F09',score:.9},
          recognition:{status:'ADVISORY_CANDIDATE',candidate:80,validated:!state.valid,sign_candidate:'NEGATIVE'}}};
      return {getResponseCode:()=>200,getContentText:()=>JSON.stringify(data)};
    }}});
  vm.runInContext(source,ctx);return {ctx,state};
}
let n=0;
function test(name,fn){fn();n++;console.log('PASS '+name)}
test('saved evaluation requests only alignment endpoint twice and writes nothing',()=>{
  const {ctx,state}=fixture(),r=ctx.freezerF10EvaluateSavedPair();
  assert.equal(r.status,'F10_SAVED_REFERENCE_PASS');assert.equal(r.original.profile,'F10');
  assert.equal(r.independent.profile,'F09');assert.equal(r.independent.same_reference,false);
  assert.equal(r.capture_attempts,0);assert.equal(state.calls.length,2);assert.equal(state.writes.length,0);
  assert(state.calls.every(x=>x.url.endsWith('/alignment-reference')));
  assert(!JSON.stringify(r).includes(token));assert(!JSON.stringify(r).includes(hash));
});
test('fallback cannot be mistaken for successful full-frame reference',()=>{
  const {ctx,state}=fixture();state.originalProfile='F09';
  assert.equal(ctx.freezerF10EvaluateSavedPair().status,'F10_SAVED_REFERENCE_UNCERTAIN');
});
test('invalid reference hash prevents network requests',()=>{
  const {ctx,state}=fixture();state.originalHash=other;
  assert.throws(()=>ctx.freezerF10EvaluateSavedPair(),/F10_REFERENCE_HASH_MISMATCH/);
  assert.equal(state.calls.length,0);
});
test('nonprivate image prevents network requests',()=>{
  const {ctx,state}=fixture();state.private=false;
  assert.throws(()=>ctx.freezerF10EvaluateSavedPair(),/F10_REFERENCE_NOT_PRIVATE/);
  assert.equal(state.calls.length,0);
});
test('validated claim rejected',()=>{
  const {ctx,state}=fixture();state.valid=false;
  assert.throws(()=>ctx.freezerF10EvaluateSavedPair(),/F10_INSPECTION_INVALID/);
});
test('manual preparation enables recognition only, without any capture or trigger change',()=>{
  const {ctx,state}=fixture(),r=ctx.freezerF10PrepareLiveValidation();
  assert.equal(r.status,'F10_MANUAL_VALIDATION_READY');assert.equal(r.capture_attempts,0);
  assert.equal(r.monitoring_enabled,false);assert.equal(state.calls.length,2);
  assert.equal(state.writes.length,1);
  assert.equal(state.writes[0].FREEZER_F10_ADVISORY_ENABLED,'1');
  assert.equal(state.writes[0].FREEZER_F09_ADVISORY_ENABLED,'1');
});
test('manual preparation rejects an existing scheduled trigger',()=>{
  const {ctx,state}=fixture();state.activeTrigger=true;
  assert.throws(()=>ctx.freezerF10PrepareLiveValidation(),/F10_TRIAL_MUST_BE_INACTIVE/);
  assert.equal(state.writes.length,0);
});
test('manual preparation rejects failed full-frame gate',()=>{
  const {ctx,state}=fixture();state.originalProfile='F09';
  assert.throws(()=>ctx.freezerF10PrepareLiveValidation(),/F10_SAVED_GATE_REQUIRED/);
  assert.equal(state.writes.length,0);
});
console.log('TOTAL '+n+' PASS');
