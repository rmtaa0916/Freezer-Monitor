const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');
const test = require('node:test');

// Isolated GAS doubles: no network, credentials, or deployed Apps Script APIs.
const source = fs.readFileSync(path.join(__dirname, '..', 'freezer_alexa_source_probe.gs'), 'utf8');
const GATE = 'FREEZER_ALEXA_PROBE_CALLER_ENABLED';
const JOURNAL = 'FREEZER_ALEXA_PROBE_R83_JOURNAL';
const TOKEN = 'a'.repeat(64);
const valid = {status:'RESPONSE_CLASSIFIED',revision:1,monitoring_enabled:false,
  fresh_frame_verified:false,usable_capture_verified:false,stream:'ABSENT',
  snapshot:'HTTP_ADDRESS_PRESENT_REVIEW_REQUIRED',expiration_seconds:300};

function fixture(enabled = true) {
  const values = new Map([['FREEZER_EXPECTED_DEVICE_ID','123'],['FREEZER_STAGING_API_TOKEN',TOKEN]]);
  if (enabled) values.set(GATE,'1');
  return {values, held:false, requests:[], onFetch:null, onSet:null};
}
function execution(state) {
  let ownsLock = false;
  const properties = {
    getProperty:key=>state.values.has(key)?state.values.get(key):null,
    setProperty:(key,value)=>{
      assert.equal(ownsLock,true,'writes require the script lock');
      if (state.onSet && state.onSet(key,value) === false) return;
      state.values.set(key,value);
    }
  };
  const context = vm.createContext({
    PropertiesService:{getScriptProperties:()=>properties},
    LockService:{getScriptLock:()=>({
      tryLock:()=>{if(state.held)return false;state.held=true;ownsLock=true;return true;},
      releaseLock:()=>{assert.equal(ownsLock,true);ownsLock=false;state.held=false;}
    })},
    freezerVaultRead_:()=>({revision:1,envelope:'synthetic-envelope'}),
    UrlFetchApp:{fetch:(url,options)=>{
      assert.equal(ownsLock,true);
      assert.equal(JSON.parse(state.values.get(JOURNAL)).state,'DISPATCHED');
      assert.equal(options.headers.Authorization,'Bearer '+TOKEN);
      assert.equal(options.followRedirects,false);
      assert.equal(options.validateHttpsCertificates,true);
      state.requests.push({url,options});
      if(state.onFetch)state.onFetch();
      return {getResponseCode:()=>200,getContentText:()=>JSON.stringify(valid)};
    }},
    console:{log:()=>{}}
  });
  vm.runInContext(source,context);
  return context.freezerRunAlexaSourceProbe;
}

test('absent journal and missing or nonexact caller gate yield zero requests',()=>{
  for(const value of [null,'','0','true','01',' 1']){
    const s=fixture(false);
    if(value!==null)s.values.set(GATE,value);
    assert.throws(()=>execution(s)(),/PROBE_CALLER_DISABLED/);
    assert.equal(s.requests.length,0);
    assert.equal(s.values.has(JOURNAL),false);
    assert.equal(s.held,false);
  }
});
test('any existing journal, even empty or corrupt, blocks dispatch',()=>{
  for(const value of ['','{broken','null','{}','0','{"state":"DISPATCHED"}','{"state":"RECEIVED"}']){
    const s=fixture();s.values.set(JOURNAL,value);
    assert.throws(()=>execution(s)(),/PROBE_JOURNAL_EXISTS/);
    assert.equal(s.requests.length,0);
    assert.equal(s.values.get(JOURNAL),value);
    assert.equal(s.held,false);
  }
});
test('overlapping caller and later duplicate result in at most one request',()=>{
  const s=fixture();const first=execution(s), second=execution(s);
  s.onFetch=()=>assert.throws(()=>second(),/ALEXA_PROBE_BUSY/);
  assert.equal(first().status,'RESPONSE_CLASSIFIED');
  assert.equal(JSON.parse(s.values.get(JOURNAL)).state,'RECEIVED');
  assert.throws(()=>execution(s)(),/PROBE_JOURNAL_EXISTS/);
  assert.equal(s.requests.length,1);
  assert.equal(s.held,false);
});
test('uncertain response retains consumed journal across fresh VM execution',()=>{
  const s=fixture();s.onFetch=()=>{throw Error('synthetic lost response');};
  assert.throws(()=>execution(s)(),/ALEXA_PROBE_OUTCOME_UNCERTAIN/);
  const consumed=s.values.get(JOURNAL);
  assert.equal(JSON.parse(consumed).state,'DISPATCHED');
  s.onFetch=null;
  assert.throws(()=>execution(s)(),/PROBE_JOURNAL_EXISTS/);
  assert.equal(s.values.get(JOURNAL),consumed);
  assert.equal(s.requests.length,1);
  assert.equal(s.held,false);
});
test('persistent write failure prevents dispatch',()=>{
  const s=fixture();s.onSet=()=>{throw Error('synthetic storage failure');};
  assert.throws(()=>execution(s)(),/synthetic storage failure/);
  assert.equal(s.requests.length,0);
  assert.equal(s.held,false);
});
test('unconfirmed reservation readback prevents dispatch',()=>{
  const s=fixture();s.onSet=()=>false;
  assert.throws(()=>execution(s)(),/PROBE_RESERVATION_UNCONFIRMED/);
  assert.equal(s.requests.length,0);
  assert.equal(s.held,false);
});
test('response journal write failure preserves consumed dispatch across restart',()=>{
  const s=fixture();s.onSet=(key,value)=>{
    if(JSON.parse(value).state==='RECEIVED')throw Error('synthetic storage failure');
  };
  assert.throws(()=>execution(s)(),/synthetic storage failure/);
  assert.equal(JSON.parse(s.values.get(JOURNAL)).state,'DISPATCHED');
  s.onSet=null;
  assert.throws(()=>execution(s)(),/PROBE_JOURNAL_EXISTS/);
  assert.equal(s.requests.length,1);
});
