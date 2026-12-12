// Isolated Apps Script integration tests; no real services or external requests.
const test=require('node:test'),assert=require('node:assert/strict'),vm=require('node:vm'),fs=require('node:fs'),path=require('node:path');
const root=path.resolve(__dirname,'..');
const src=['freezer_integrated_check.gs','freezer_monitor_preflight.gs','freezer_log_rotation_plan.gs'].map(n=>fs.readFileSync(path.join(root,n),'utf8')).join('\n');
const now=1700000000000;
function fixture(last=1,grid=1001){
 const props=new Map([['FREEZER_TRIAL_SPREADSHEET_ID','synthetic_sheet_0001'],['FREEZER_STAGING_API_TOKEN','f'.repeat(64)],['FREEZER_EXPECTED_DEVICE_ID','123'],['FREEZER_PANEL_ALIGNMENT_V1','fixture']]);
 const writes=[],triggers=[];
 const p={getProperty:k=>props.get(k)??null,setProperty(k,v){writes.push('set:'+k);props.set(k,v);return this},deleteProperty(k){writes.push('delete:'+k);props.delete(k);return this}};
 let time=now;
 class Clock extends Date{static now(){return time}}
 const c=vm.createContext({Date:Clock,console:{log(){}},PropertiesService:{getScriptProperties:()=>p},LockService:{getScriptLock:()=>({tryLock:()=>true,releaseLock(){}})},freezerVaultRead_:()=>({revision:1}),DriveApp:{Access:{PRIVATE:'PRIVATE'},getFileById:()=>({isTrashed:()=>false,getSharingAccess:()=>'PRIVATE',getEditors:()=>[],getViewers:()=>[]})},SpreadsheetApp:{openById:()=>({getSheetByName:()=>({getLastRow:()=>last,getMaxRows:()=>grid,getLastColumn:()=>17,getRange:()=>({getValues:()=>[c.freezerTrialHeaders_()]})})})},ScriptApp:{getProjectTriggers:()=>triggers.slice(),deleteTrigger:t=>{writes.push('delete-trigger');triggers.splice(triggers.indexOf(t),1)},newTrigger:name=>({timeBased:()=>({everyMinutes:n=>({create:()=>{assert.equal(n,5);writes.push('create-trigger');const t={getHandlerFunction:()=>name};triggers.push(t);return t}})})})}});
 vm.runInContext(src,c);return {c,props,writes,triggers,setTime:t=>{time=t}};
}
for(const [last,grid,allowed] of [[1,1001,true],[1,866,true],[1,865,false],[136,1001,true],[136,1000,false],[137,2000,false],[879,1000,false],[1,1,false],[0,1001,false],[1,NaN,false],[1.5,1001,false],[136,136,false]]){
 test('capacity parity '+last+'/'+grid,()=>{const f=fixture(last,grid);assert.equal(f.c.freezerMonitoringPreflight().fullTrialCapacity,allowed);assert.equal(f.c.freezerFullTrialCapacity_(last,grid),allowed)});
}
for(const [last,grid] of [[1,865],[136,1000],[137,2000],[879,1000]]){
 test('start blocked before scheduler writes '+last+'/'+grid,()=>{const f=fixture(last,grid);assert.throws(()=>f.c.freezerStartTrial(),/TRIAL_LOG_INSUFFICIENT_CAPACITY/);assert.equal(f.triggers.length,0);assert.equal(f.writes.length,0)});
}
test('72h cutoff removes mock trigger and does not silently extend',()=>{const f=fixture();f.c.freezerStartTrial();const cfg=JSON.parse(f.props.get('FREEZER_TRIAL_CONTROL_V1'));assert.equal(cfg.ends-cfg.started,259200000);assert.equal(f.c.freezerTrialTickDecision_(cfg,cfg.ends-1),'RUN');f.setTime(cfg.ends);assert.equal(f.c.freezerScheduledTrialTickCore_(),'EXPIRED');assert.equal(f.triggers.length,0);assert.equal(f.props.has('FREEZER_TRIAL_CONTROL_V1'),false);assert.equal(f.c.freezerMonitoringPreflight().trialState,'INACTIVE');assert.equal(f.c.freezerScheduledTrialTickCore_(),'INACTIVE');assert.equal(f.triggers.length,0)});
test('new bounded trial may start only through original start path with sufficient capacity',()=>{const f=fixture(136,1001);f.c.freezerStartTrial();const old=JSON.parse(f.props.get('FREEZER_TRIAL_CONTROL_V1'));f.setTime(old.ends);assert.equal(f.c.freezerScheduledTrialTickCore_(),'EXPIRED');f.c.freezerStartTrial();const next=JSON.parse(f.props.get('FREEZER_TRIAL_CONTROL_V1'));assert.equal(next.started,old.ends);assert.equal(next.ends-next.started,259200000);assert.equal(f.triggers.length,1)});
test('rotation evidence never changes scheduler state or authorizes continuation',()=>{const f=fixture(879,1000);const hash='a'.repeat(64);const p=f.c.freezerMonitoringPreflight();const r=f.c.freezerPlanLogRotation_({...p,sourceDigest:hash,currentSourceDigest:hash,schemaVerified:true,receiptsReconciled:true,archive:{distinctPrivateTarget:true,schemaVerified:true,rowCount:879,sourceDigest:hash,readbackDigest:hash,readbackVerified:true}});assert.equal(r.status,'OWNER_REVIEW_READY');assert.equal(r.activationAuthorized,false);assert.equal(f.writes.length,0);assert.equal(f.triggers.length,0)});
