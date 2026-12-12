const test=require('node:test'),assert=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm'),crypto=require('node:crypto'),path=require('node:path');
const root=path.resolve(__dirname,'..');
const c=vm.createContext({Date});
vm.runInContext(['freezer_integrated_check.gs','freezer_log_rotation_plan.gs','freezer_archive_evidence.gs'].map(n=>fs.readFileSync(path.join(root,n),'utf8')).join('\n'),c);
const sha=v=>crypto.createHash('sha256').update(v,'utf8').digest('hex');
const headers=Array.from(c.freezerTrialHeaders_());
function snapshot(n=879){
  const values=[headers.slice()];
  for(let i=1;i<n;i++)values.push([new Date(1700000000000+i*300000).toISOString(),'','',i.toString(16).padStart(16,'0'),'INTEGRATED_CHECK_COMPLETE','ALIGNED',0.91,'CLOCK_OK','ADVISORY','AVAILABLE_ADVISORY',79,1,'','',79,'','NO_ERROR']);
  return {values,formulas:values.map(r=>r.map(()=>''))};
}
function fixture(n=879){return {sourceId:'fixture_source',archiveId:'fixture_archive',sourcePrivate:true,distinctPrivateTarget:true,headers:headers.slice(),before:snapshot(n),archive:snapshot(n),after:snapshot(n)}}
function verify(f){return c.freezerVerifyArchiveReadback_(f,sha)}
function checkBlocked(f,reason){const out=verify(f);assert.equal(out.status,'BLOCKED');assert.equal(out.reason,reason);assert.equal(out.readbackVerified,false);assert.equal(out.writeAuthorized,false);assert.equal(out.activationAuthorized,false)}
test('complete 878-observation archive produces evidence consumable by rotation planner',()=>{const f=fixture(),r=verify(f);assert.equal(r.status,'ARCHIVE_READBACK_VERIFIED');assert.equal(r.rowCount,879);assert.equal(r.sourceDigest,r.readbackDigest);assert.equal(r.sourceDigest,r.currentSourceDigest);assert.equal(r.writeAuthorized,false);assert.equal(r.activationAuthorized,false);assert.equal('canonical' in r,false);const plan=c.freezerPlanLogRotation_({lastRow:879,gridRows:1000,sourceDigest:r.sourceDigest,currentSourceDigest:r.currentSourceDigest,schemaVerified:r.schemaVerified,trialState:'INACTIVE',leaseState:'NONE',ownedTriggerCount:0,renewalReview:false,receiptsReconciled:true,archive:r});assert.equal(plan.status,'OWNER_REVIEW_READY');assert.equal(plan.deleteHistoricalRows,false)});
test('missing archive row rejected',()=>{const f=fixture();f.archive.values.pop();f.archive.formulas.pop();checkBlocked(f,'ARCHIVE_ROW_COUNT_MISMATCH')});
test('changed note rejected',()=>{const f=fixture();f.archive.values[878][13]='edited';checkBlocked(f,'ARCHIVE_CONTENT_MISMATCH')});
test('numeric to string coercion rejected',()=>{const f=fixture();f.archive.values[5][10]='79';checkBlocked(f,'ARCHIVE_CONTENT_MISMATCH')});
test('row reorder rejected',()=>{const f=fixture();[f.archive.values[1],f.archive.values[2]]=[f.archive.values[2],f.archive.values[1]];checkBlocked(f,'ARCHIVE_CONTENT_MISMATCH')});
test('formula even with identical value rejected',()=>{const f=fixture();f.archive.formulas[5][10]='=79';checkBlocked(f,'ARCHIVE_FORMULA_REVIEW_REQUIRED')});
test('original changed after readback rejected',()=>{const f=fixture();f.after.values[5][13]='changed';checkBlocked(f,'SOURCE_CHANGED_SINCE_ARCHIVAL')});
test('same storage target rejected',()=>{const f=fixture();f.archiveId=f.sourceId;checkBlocked(f,'ARCHIVE_IDENTITY_OR_PRIVACY_UNVERIFIED')});
test('nonprivate archive rejected',()=>{const f=fixture();f.distinctPrivateTarget=false;checkBlocked(f,'ARCHIVE_IDENTITY_OR_PRIVACY_UNVERIFIED')});
test('nonprivate source rejected',()=>{const f=fixture();f.sourcePrivate=false;checkBlocked(f,'ARCHIVE_IDENTITY_OR_PRIVACY_UNVERIFIED')});
test('header change rejected',()=>{const f=fixture();f.archive.values[0][0]='other';checkBlocked(f,'ARCHIVE_HEADER_MISMATCH')});
test('missing formulas rejected',()=>{const f=fixture();f.archive.formulas=[];checkBlocked(f,'ARCHIVE_SHAPE_INVALID')});
test('short row rejected',()=>{const f=fixture();f.archive.values[4].pop();checkBlocked(f,'ARCHIVE_ROW_SHAPE_INVALID')});
test('invalid numeric cell rejected',()=>{const f=fixture();f.archive.values[4][6]=Infinity;checkBlocked(f,'ARCHIVE_CELL_TYPE_INVALID')});
test('dates preserve type and instant',()=>{const f=fixture(2);for(const s of [f.before,f.archive,f.after])s.values[1][0]=new Date(1700000000000);assert.equal(verify(f).status,'ARCHIVE_READBACK_VERIFIED');f.archive.values[1][0]=new Date(1700000001000);checkBlocked(f,'ARCHIVE_CONTENT_MISMATCH')});
test('empty strings distinct from zero',()=>{const f=fixture(2);f.archive.values[1][12]=0;checkBlocked(f,'ARCHIVE_CONTENT_MISMATCH')});
test('identical snapshot but bad digest fails closed',()=>{const f=fixture(2);const r=c.freezerVerifyArchiveReadback_(f,()=> 'not-a-hash');assert.equal(r.reason,'ARCHIVE_HASH_INVALID')});
test('hash adapter exception fails closed',()=>{const f=fixture(2);const r=c.freezerVerifyArchiveReadback_(f,()=>{throw Error('fixture')});assert.equal(r.reason,'ARCHIVE_HASH_UNAVAILABLE')});
test('no mutation of inputs',()=>{const f=fixture(3),before=JSON.stringify(f);verify(f);assert.equal(JSON.stringify(f),before)});
