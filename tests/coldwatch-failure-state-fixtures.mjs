import assert from 'node:assert/strict';
import vm from 'node:vm';
import {readFileSync} from 'node:fs';
const read=p=>readFileSync(new URL('../'+p,import.meta.url),'utf8');
const logs=[], rows=[], mem=new Map();
const properties={getProperty:k=>mem.get(k)??null,setProperty:(k,v)=>mem.set(k,v)};
const tab={getLastRow:()=>1+rows.length,appendRow:r=>rows.push(Array.from(r))};
let now=Date.parse('2026-12-20T04:00:00Z'),fixture,posts=0,start=now;
class FakeDate extends Date { constructor(...args){super(...(args.length?args:[now]));} static now(){return now;} }
const nodeMap=new Map(), dom=id=>{if(!nodeMap.has(id))nodeMap.set(id,{dataset:{}});return nodeMap.get(id)};
const context=vm.createContext({Date:FakeDate,Intl,console:{log:(...a)=>logs.push(a.join(' '))},
  LockService:{getScriptLock:()=>({tryLock:()=>true,releaseLock(){}})},PropertiesService:{getScriptProperties:()=>properties},
  Utilities:{getUuid:()=>String(now),sleep:()=>{throw Error('unexpected retry')}},
  freezerVaultRead_:()=>({revision:1,envelope:'synthetic'}),
  UrlFetchApp:{fetch:(endpoint,options)=>{
    assert.ok(endpoint.endsWith('/integrated-check'));posts++;
    return {getResponseCode:()=>200,getContentText:()=>JSON.stringify({...fixture,request_id:options.headers['X-Freezer-Request-Id']})};
  }},
  document:{getElementById:dom}});
vm.runInContext(read('freezer_integrated_check.gs'),context,{timeout:1000});
vm.runInContext(read('webapp/coldwatch/Code.gs'),context,{timeout:1000});
context.freezerTrialTab_=()=>tab;
for(const [k,v] of Object.entries({FREEZER_STAGING_API_TOKEN:'a'.repeat(64),FREEZER_EXPECTED_DEVICE_ID:'1',FREEZER_PANEL_ALIGNMENT_V1:'fixture'}))mem.set(k,v);
const html=read('webapp/coldwatch/spatial/base/Index.html').split('\n');
const common=html.find(l=>l.startsWith("const $=id=>document.getElementById"));
const health=html.find(l=>l.startsWith("function healthFor("));
const render=html.find(l=>l.startsWith("function render(){"));
assert.ok(common&&health&&render);
vm.runInContext("const window={};"+common+"\n"+health+"\n"+render+"\nfunction renderChart(){} function renderEvents(){} function renderTable(){} function renderCamera(){} function noteReadingUpdate(){} function show(rows,broken){data={rows,threshold:79,intervalMinutes:5,generatedAt:Date.now()};failed=broken;render();return {value:$('value').textContent,health:$('health').textContent,context:$('valueContext').textContent,current:healthFor(rows.at(-1),Date.now(),79,broken).current}}",context,{timeout:1000});
const adapterCode=read('webapp/coldwatch/spatial/src/data/adapter.js');const {adaptDashboard}=await import('data:text/javascript;base64,'+Buffer.from(adapterCode).toString('base64'));
const clock=ms=>new Date(ms+28800000).toISOString().slice(0,19)+'+08:00';
const base={revision:1,monitoring_enabled:false,fresh_frame_verified:false,purpose:'advisory_only'};
const sample=(sec,fingerprint,status='ADVISORY_CANDIDATE',mag=85)=>({...base,status:'INTEGRATED_CHECK_COMPLETE',fingerprint,
 freshness:{status:'CLOCK_AGE_CANDIDATE_OK',verified:false},diagnostics:{clock_candidate:clock(now-sec*1000),
 alignment:{status:'ALIGNMENT_OK'},recognition:{status,validated:false,candidate:mag}}});
const normalized=()=>rows.map(r=>context.normalizeDashboardRow_(r));
function run(label,input,reason,value){fixture=input;const before=posts;
  const result=context.freezerIntegratedCheck_(true);
  assert.equal(posts,before+1,label+' POST count');
  const row=rows.at(-1), rr=normalized(), latest=rr.at(-1), screen=context.show(rr,false);
  assert.equal(row[16],reason,label+' diagnostic reason');
  assert.equal(row[10],value===null?'':value,label+' appended reading');
  assert.equal(latest.value,value,label+' normalized reading');
  assert.equal(screen.current,value!==null,label+' current flag');
  assert.equal(screen.value,value===null?'—':'−'+value+'°C',label+' hero');
  assert.equal(adaptDashboard({data:{rows:rr},health:{current:screen.current}}).value,value,label+' spatial');
  return {result,reason:row[16],ui:screen.health};
}
context.freezerTestTrialScheduler();context.freezerTestMonitoringLossPolicy();
const results={};
results.fresh=run('fresh',sample(1,'0000000000000001'),'NO_ERROR',85);
now+=300000;
results.missing=run('missing',{...base,status:'FRAME_DECODE_FAILED',decoder_reason:'UPSTREAM_NOT_FOUND'},'UPSTREAM_NOT_FOUND',null);
now+=300000;
results.stale=run('stale',sample(181,'0000000000000002'),'CLOCK_STALE',null);
now+=300000;
results.unread=run('unreadable',sample(1,'0000000000000003','DIGIT_PAIR_UNCERTAIN'),'DIGIT_PAIR_UNCERTAIN',null);
now+=300000;
const good=sample(1,'0000000000000004','ADVISORY_CANDIDATE',82);
results.recovery=run('recovery',good,'NO_ERROR',82);
now+=300000;
const replay={...good,diagnostics:{...good.diagnostics,clock_candidate:clock(now-1000)}};
results.replay=run('repeat fingerprint',replay,'REPEATED_FRAME',null);
now+=300000;
const noAdvance={...good,fingerprint:'0000000000000005'};
 // New fingerprint, but clock matches the last accepted observation.
 // Call the visibility gate directly so the stale-age gate does not mask it.
const d0=context.freezerRecordVisibility_(properties,noAdvance,null,now);
assert.equal(d0.rejection,'CLOCK_NOT_ADVANCING');
assert.equal(context.freezerTrialDiagnosticReason_(noAdvance,null,d0.rejection),'CLOCK_NOT_ADVANCING');
const saved=normalized().slice(0,-1);
const previous=now;now=Date.parse(rows[4][0])+660000;
assert.equal(context.show(saved,false).current,false);
assert.equal(context.show(saved,false).health,'Update delayed');
assert.equal(context.show(saved,true).current,false);
now=Date.parse(rows[4][0])+6*60000-1;
assert.equal(context.show(saved,false).current,true);
now+=1;
assert.equal(context.show(saved,false).current,false);
assert.equal(context.show(saved,false).health,'Update delayed');
assert.equal(context.healthFor(saved.at(-1),Date.parse(rows[4][0])+11*60000,79,false,10).current,false);
now=previous;
console.log(Object.entries(results).map(([k,v])=>k+':'+v.reason).join(' '));
console.log('PASS row+dashboard+spatial, delay boundary 6m, nonadvancing clock, disconnect; POSTS='+posts+' synthetic');
