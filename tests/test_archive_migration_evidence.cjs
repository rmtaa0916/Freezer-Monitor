const test=require('node:test'),assert=require('node:assert/strict'),vm=require('node:vm'),fs=require('node:fs'),crypto=require('node:crypto'),path=require('node:path');
const root=path.resolve(__dirname,'..');
const src=['freezer_integrated_check.gs','freezer_archive_evidence.gs','freezer_archive_migration_evidence.gs'].map(n=>fs.readFileSync(path.join(root,n),'utf8')).join('\n');
function fixture(opt={}){
 const ids=['fixture_source_01','fixture_archive_01','fixture_nextlog_01'];
 const props=new Map([['FREEZER_TRIAL_SPREADSHEET_ID',ids[0]],['FREEZER_ARCHIVE_REVIEW_TARGET_ID',ids[1]],['FREEZER_NEXT_LOG_REVIEW_TARGET_ID',ids[2]]]);
 let releases=0,reads=0;
 const context=vm.createContext({Date,console:{log(){}},PropertiesService:{getScriptProperties:()=>({getProperty:k=>props.get(k)??null})},LockService:{getScriptLock:()=>({tryLock:()=>!opt.busy,releaseLock:()=>releases++})},ScriptApp:{getProjectTriggers:()=>opt.trigger?[{getHandlerFunction:()=> 'freezerScheduledTrialTick'}]:[]},DriveApp:{Access:{PRIVATE:'PRIVATE'},getFileById:id=>({isTrashed:()=>false,getSharingAccess:()=>id===opt.publicId?'PUBLIC':'PRIVATE',getEditors:()=>[],getViewers:()=>[]})},SpreadsheetApp:{openById:id=>({getSheetByName:()=>{const s=sheets[id];return {getLastRow:()=>s.values.length,getMaxRows:()=>s.grid,getLastColumn:()=>s.cols||17,getRange:()=>({getValues:()=>{if(id===ids[0])reads++;const v=JSON.parse(JSON.stringify(s.values));if(id===ids[0]&&opt.changeOnRead===reads)v[1][13]='changed';return v},getFormulas:()=>s.formulas})}}})},Utilities:{DigestAlgorithm:{SHA_256:1},Charset:{UTF_8:1},computeDigest:(a,s)=>Array.from(crypto.createHash('sha256').update(s,'utf8').digest())}});
 vm.runInContext(src,context);
 const headers=Array.from(context.freezerTrialHeaders_());
 function snapshot(n,grid){const values=[headers.slice()];for(let i=1;i<n;i++)values.push([new Date(1700000000000+i*300000).toISOString(),'','','0123456789abcdef','INTEGRATED_CHECK_COMPLETE','ALIGNED',0.9,'CLOCK_OK','ADVISORY','AVAILABLE_ADVISORY',79,1,'','',79,'','NO_ERROR']);return {values,formulas:values.map(r=>r.map(()=>'')),grid}}
 const sheets={[ids[0]]:snapshot(879,1000),[ids[1]]:snapshot(879,1000),[ids[2]]:snapshot(1,1001)};
 return {context,ids,props,sheets,releases:()=>releases};
}
function verify(f){return f.context.freezerArchiveMigrationEvidence()}
function blocked(f,reason){const r=verify(f);assert.equal(r.status,'BLOCKED');assert.equal(r.reason,reason);assert.equal(r.writeAuthorized,false);assert.equal(r.activationAuthorized,false)}
test('actual service read path checks 878 observations and separate empty log',()=>{const f=fixture(),r=verify(f);assert.equal(r.status,'MIGRATION_STORAGE_VERIFIED_REVIEW_REQUIRED');assert.equal(r.historicalDataRows,878);assert.equal(r.newLogGridRows,1001);assert.equal(r.writeAuthorized,false);assert.equal(r.activationAuthorized,false);assert.equal(f.releases(),1);assert.ok(!JSON.stringify(r).includes('fixture_source_01'))});
test('target aliases blocked',()=>{const f=fixture();f.props.set('FREEZER_NEXT_LOG_REVIEW_TARGET_ID',f.ids[0]);blocked(f,'MIGRATION_TARGETS_INVALID')});
test('pending renewal blocked',()=>{const f=fixture();f.props.set('FREEZER_RENEWAL_INTENT_V1','fixture');blocked(f,'MONITOR_STATE_REVIEW_REQUIRED')});
test('visible scheduler trigger blocks audit readiness',()=>blocked(fixture({trigger:true}),'MONITOR_STATE_REVIEW_REQUIRED'));
test('private archive required',()=>blocked(fixture({publicId:'fixture_archive_01'}),'MIGRATION_TARGET_NOT_PRIVATE'));
test('extra populated columns rejected',()=>{const f=fixture();f.sheets[f.ids[0]].cols=18;blocked(f,'MIGRATION_TARGET_SCHEMA_INVALID')});
test('archive mismatch rejected',()=>{const f=fixture();f.sheets[f.ids[1]].values[1][13]='modified';blocked(f,'ARCHIVE_CONTENT_MISMATCH')});
test('source changes during final re-read rejected',()=>blocked(fixture({changeOnRead:3}),'SOURCE_CHANGED_SINCE_ARCHIVAL'));
test('next log must be empty',()=>{const f=fixture(),s=f.sheets[f.ids[2]];s.values.push(f.sheets[f.ids[0]].values[1].slice());s.formulas.push(Array(17).fill(''));blocked(f,'NEXT_LOG_NOT_EMPTY_OR_INSUFFICIENT')});
test('next log must have full grid capacity',()=>{const f=fixture();f.sheets[f.ids[2]].grid=866;blocked(f,'NEXT_LOG_NOT_EMPTY_OR_INSUFFICIENT')});
test('busy lock refuses read and does not release unowned lock',()=>{const f=fixture({busy:true});blocked(f,'MONITOR_BUSY');assert.equal(f.releases(),0)});
