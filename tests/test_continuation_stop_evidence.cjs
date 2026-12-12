const test=require('node:test'),assert=require('node:assert/strict'),vm=require('node:vm'),fs=require('node:fs'),path=require('node:path');
const root=path.resolve(__dirname,'..');const src=['freezer_integrated_check.gs','freezer_continuation_review.gs'].map(n=>fs.readFileSync(path.join(root,n),'utf8')).join('\n');
const start=1700000000000,end=start+259200000,now=end+60000,hash='a'.repeat(64);
function fixture(opt={}){
 const cfg={v:1,active:true,started:start,ends:end,nextAllowed:end,threshold:79,email:null,spreadsheetId:'fixture_sheet_0001',lease:null};
 const props=new Map([['FREEZER_TRIAL_CONTROL_V1',JSON.stringify(cfg)]]);
 let triggers=[{getHandlerFunction:()=> 'freezerScheduledTrialTick'}];
 class Clock extends Date{static now(){return now}}
 const p={getProperty:k=>props.get(k)??null,setProperty(k,v){if(opt.failEvidence&&k==='FREEZER_TRIAL_STOP_EVIDENCE_V1')throw Error('fixture');props.set(k,v)},deleteProperty:k=>props.delete(k)};
 const c=vm.createContext({Date:Clock,console:{log(){}},PropertiesService:{getScriptProperties:()=>p},LockService:{getScriptLock:()=>({tryLock:()=>true,releaseLock(){}})},ScriptApp:{getProjectTriggers:()=>triggers.slice(),deleteTrigger:t=>{if(opt.failTrigger)throw Error('fixture');triggers=triggers.filter(x=>x!==t)}}});
 vm.runInContext(src,c);
 return {c,p,props,triggerCount:()=>triggers.length};
}
function input(f){return {stopEvidence:JSON.parse(f.props.get('FREEZER_TRIAL_STOP_EVIDENCE_V1')),expectedTrialStarted:start,preflight:{status:'PREFLIGHT_COMPLETE',trialState:'INACTIVE',leaseState:'NONE',ownedTriggerCount:0,renewalReview:false,fullTrialCapacity:true,lastRow:1,availableRows:1000},receiptsReconciled:true,lastVerifiedHealthAt:end,sessionReady:true,archive:{status:'ARCHIVE_READBACK_VERIFIED',readbackVerified:true,sourceDigest:hash,readbackDigest:hash,currentSourceDigest:hash}}}
test('normal scheduler expiry records terminal evidence but cannot authorize restart',()=>{const f=fixture();assert.equal(f.c.freezerScheduledTrialTickCore_(),'EXPIRED');assert.equal(f.triggerCount(),0);assert.equal(f.props.has('FREEZER_TRIAL_CONTROL_V1'),false);const s=input(f),r=f.c.freezerContinuationReview_(s,now);assert.equal(s.stopEvidence.reason,'TIME_LIMIT');assert.equal(r.status,'OWNER_REVIEW_REQUIRED');assert.equal(r.activationAuthorized,false);assert.equal(r.automaticRestartEnabled,false)});
for(const reason of ['OPERATOR_STOP','ROW_LIMIT'])test(reason+' cannot be treated as normal expiry',()=>{const f=fixture();f.c.freezerStopTrialLocked_(f.p,reason);assert.equal(f.c.freezerContinuationReview_(input(f),now).status,'BLOCKED')});
test('manual stop after expiry supersedes previous expiry evidence',()=>{const f=fixture();f.c.freezerScheduledTrialTickCore_();f.c.freezerStopTrial();assert.equal(f.c.freezerContinuationReview_(input(f),now).status,'BLOCKED')});
test('failed trigger cleanup leaves nonterminal evidence',()=>{const f=fixture({failTrigger:true});assert.throws(()=>f.c.freezerScheduledTrialTickCore_());assert.equal(input(f).stopEvidence.phase,'STOPPING');assert.equal(f.c.freezerContinuationReview_(input(f),now).status,'BLOCKED')});
test('stop evidence write failure never prevents stopping',()=>{const f=fixture({failEvidence:true});f.c.freezerStopTrial();assert.equal(f.triggerCount(),0);assert.equal(f.props.has('FREEZER_TRIAL_CONTROL_V1'),false);assert.equal(f.props.has('FREEZER_TRIAL_STOP_EVIDENCE_V1'),false)});
for(const [label,mutate,reason] of [
 ['wrong generation',s=>s.expectedTrialStarted++,'STOP_EVIDENCE_REVIEW_REQUIRED'],
 ['stale health',s=>s.lastVerifiedHealthAt=0,'HEALTH_REVIEW_REQUIRED'],
 ['unknown session',s=>s.sessionReady=false,'HEALTH_REVIEW_REQUIRED'],
 ['duplicate trigger',s=>s.preflight.ownedTriggerCount=1,'MONITOR_STATE_REVIEW_REQUIRED'],
 ['renewal pending',s=>s.preflight.renewalReview=true,'MONITOR_STATE_REVIEW_REQUIRED'],
 ['unreconciled receipt',s=>s.receiptsReconciled=false,'MONITOR_STATE_REVIEW_REQUIRED'],
 ['archive changed',s=>s.archive.currentSourceDigest='b'.repeat(64),'ARCHIVE_REVIEW_REQUIRED'],
 ['old log still active',s=>s.preflight.lastRow=879,'NEW_LOG_CAPACITY_REQUIRED']
])test(label,()=>{const f=fixture();f.c.freezerScheduledTrialTickCore_();const s=input(f);mutate(s);assert.equal(f.c.freezerContinuationReview_(s,now).reason,reason)});
test('expired handoff window cannot restart',()=>{const f=fixture();f.c.freezerScheduledTrialTickCore_();assert.equal(f.c.freezerContinuationReview_(input(f),end+600001).status,'BLOCKED')});
