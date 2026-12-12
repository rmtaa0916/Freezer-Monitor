const test=require('node:test'),assert=require('node:assert/strict'),vm=require('node:vm'),fs=require('node:fs'),crypto=require('node:crypto'),path=require('node:path');
const root=path.resolve(__dirname,'..');
const read=n=>fs.readFileSync(path.join(root,n),'utf8');
const src=['webapp/coldwatch/Code.gs','webapp/coldwatch/ArchiveHistory.gs','freezer_archive_evidence.gs','freezer_integrated_check.gs'].map(read).join('\n');
const digest=s=>crypto.createHash('sha256').update(s,'utf8').digest('hex');
function fixture(opt={}){
 const props=new Map([['DASHBOARD_SPREADSHEET_ID','active_fixture_0001'],['DASHBOARD_OWNER_EMAIL','owner@example.test']]);
 const c=vm.createContext({Date,PropertiesService:{getScriptProperties:()=>({getProperty:k=>props.get(k)??null})},Session:{getActiveUser:()=>({getEmail:()=>opt.viewer?'viewer@example.test':'owner@example.test'})},Utilities:{DigestAlgorithm:{SHA_256:1},Charset:{UTF_8:1},computeDigest:(a,s)=>Array.from(Buffer.from(digest(s),'hex'))},DriveApp:{Access:{PRIVATE:'PRIVATE'},getFileById:()=>({isTrashed:()=>false,getSharingAccess:()=>opt.public?'ANYONE':'PRIVATE',getEditors:()=>[],getViewers:()=>[]})},SpreadsheetApp:{openById:id=>({getSheetByName:()=>{const a=archives[id];return {getLastRow:()=>a.values.length,getMaxRows:()=>1001,getLastColumn:()=>opt.extra?18:17,getRange:()=>({getValues:()=>a.values,getFormulas:()=>a.formulas})}}})}});
 vm.runInContext(src,c);
 const headers=Array.from(c.freezerTrialHeaders_());
 function archive(start,count){const values=[headers.slice()];for(let i=0;i<count;i++)values.push([new Date(start+i*300000).toISOString(),'','','0123456789abcdef','INTEGRATED_CHECK_COMPLETE','ALIGNED',0.9,'CLOCK_AGE_CANDIDATE_OK','ADVISORY','AVAILABLE_ADVISORY',79,1,'','PRIVATE_REVIEW_NOTE',79,'','NO_ERROR']);return {values,formulas:values.map(r=>r.map(()=>''))}}
 const archives={archive_fixture_01:archive(1700000000000,878),archive_fixture_02:archive(1700000000000+878*300000,3)};
 function entry(id){const a=archives[id],e=c.freezerArchiveSnapshotEvidence_(a.values,a.formulas,headers);return {id,rowCount:a.values.length,sha256:digest(e.canonical)}}
 function config(list){props.set('DASHBOARD_VERIFIED_ARCHIVES_V1',JSON.stringify(list))}
 return {c,props,archives,entry,config};
}
test('archive digest parity with capture project and 878 historical rows',()=>{const f=fixture();f.config([f.entry('archive_fixture_01')]);const r=f.c.getFreezerArchivedHistory();assert.equal(r.rows.length,878);assert.equal(r.liveEvidence,false);assert.equal(r.archiveCount,1);assert.ok(r.rows.every(x=>x.historical===true));assert.ok(!JSON.stringify(r).includes('PRIVATE_REVIEW_NOTE'));assert.ok(!JSON.stringify(r).includes('archive_fixture_01'))});
test('multiple verified archives retain chronological order',()=>{const f=fixture();f.config([f.entry('archive_fixture_01'),f.entry('archive_fixture_02')]);assert.equal(f.c.getFreezerArchivedHistory().rows.length,881)});
test('owner-only even in public dashboard mode',()=>{const f=fixture({viewer:true});f.props.set('DASHBOARD_ACCESS_MODE','PUBLIC');assert.throws(()=>f.c.getFreezerArchivedHistory(),/Dashboard access denied/)});
test('no configuration returns no history',()=>{const f=fixture();assert.equal(f.c.getFreezerArchivedHistory().status,'NO_ARCHIVES_CONFIGURED')});
test('same active spreadsheet cannot be archive',()=>{const f=fixture();f.config([{...f.entry('archive_fixture_01'),id:'active_fixture_0001'}]);assert.throws(()=>f.c.getFreezerArchivedHistory(),/ARCHIVE_CONFIG_INVALID/)});
test('duplicate archive cannot be read twice',()=>{const f=fixture(),e=f.entry('archive_fixture_01');f.config([e,e]);assert.throws(()=>f.c.getFreezerArchivedHistory(),/ARCHIVE_CONFIG_INVALID/)});
test('out-of-order archives rejected',()=>{const f=fixture();f.config([f.entry('archive_fixture_02'),f.entry('archive_fixture_01')]);assert.throws(()=>f.c.getFreezerArchivedHistory(),/ARCHIVE_TIME_ORDER_REVIEW_REQUIRED/)});
test('mutated archive rejected on readback',()=>{const f=fixture();f.config([f.entry('archive_fixture_01')]);f.archives.archive_fixture_01.values[1][13]='modified';assert.throws(()=>f.c.getFreezerArchivedHistory(),/ARCHIVE_DIGEST_MISMATCH/)});
test('public archive rejected',()=>{const f=fixture({public:true});f.config([f.entry('archive_fixture_01')]);assert.throws(()=>f.c.getFreezerArchivedHistory(),/ARCHIVE_NOT_PRIVATE/)});
test('extra populated columns rejected',()=>{const f=fixture({extra:true});f.config([f.entry('archive_fixture_01')]);assert.throws(()=>f.c.getFreezerArchivedHistory(),/ARCHIVE_SHAPE_MISMATCH/)});
test('archive formulas rejected',()=>{const f=fixture();f.config([f.entry('archive_fixture_01')]);f.archives.archive_fixture_01.formulas[1][10]='=79';assert.throws(()=>f.c.getFreezerArchivedHistory(),/ARCHIVE_FORMULA_REVIEW_REQUIRED/)});
test('row count mismatch rejected',()=>{const f=fixture();f.config([f.entry('archive_fixture_01')]);f.archives.archive_fixture_01.values.pop();assert.throws(()=>f.c.getFreezerArchivedHistory(),/ARCHIVE_SHAPE_MISMATCH/)});
test('archive count bounded',()=>{const f=fixture(),e=f.entry('archive_fixture_01');f.config([e,e,e,e]);assert.throws(()=>f.c.getFreezerArchivedHistory(),/ARCHIVE_CONFIG_INVALID/)});
test('live dashboard reader not changed to include archived observations',()=>{const f=fixture();assert.ok(!f.c.readDashboardData_.toString().includes('getFreezerArchivedHistory'));assert.ok(!f.c.readDashboardData_.toString().includes('DASHBOARD_VERIFIED_ARCHIVES_V1'))});
