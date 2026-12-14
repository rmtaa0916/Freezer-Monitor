const {test}=require('node:test');
const assert=require('node:assert/strict');
const fs=require('node:fs');
const vm=require('node:vm');
const path=require('node:path');
const crypto=require('node:crypto');
const source=fs.readFileSync(path.join(__dirname,'..','freezer_cycle_rollover.gs'),'utf8');
const headers=Array.from({length:17},(_,i)=>'H'+i);
const cfg={v:1,active:true,started:100,ends:259200100,nextAllowed:0,lease:null,spreadsheetId:'private',threshold:79,email:'configured'};
const now=cfg.ends+1000;
function harness(opts={}){
 const map=new Map([['FREEZER_TRIAL_AUTO_CONTINUE_V1','1'],['FREEZER_TRIAL_SPREADSHEET_ID','private'],['FREEZER_TRIAL_CONTROL_V1',JSON.stringify(cfg)],['FREEZER_TRIAL_ALERT_V1','preserved']]);
 const p={getProperty:k=>map.get(k)||null,setProperty:(k,v)=>map.set(k,v),deleteProperty:k=>map.delete(k)};
 const sheets=new Map();let copied=0,clears=0;
 const tab=(id,rows)=>{
  const t={id,rows:structuredClone(rows),getLastRow(){return this.rows.length;},getLastColumn(){return 17;},getMaxRows(){return opts.grid||1000;},getSheetId(){return id;},getParent(){return ss;},
   getRange(row,col,count,width){return {
    getValues:()=>structuredClone(t.rows.slice(row-1,row-1+count)),
    getFormulas:()=>Array.from({length:count},()=>Array(width).fill('')),
    getNotes:()=>Array.from({length:count},()=>Array(width).fill('')),
    clearContent(){clears++;if(opts.failClear)throw Error('clear');t.rows=t.rows.slice(0,1);},
    clearNote(){}
   };}};
  return t;
 };
 const ss={getSheetByName:n=>sheets.get(n)||null,insertSheet(n,{template}){copied++;const a=tab(20+copied,template.rows);if(opts.badArchive)a.rows[1][0]='altered';sheets.set(n,a);return a;}};
 const active=tab(10,[headers,Array(17).fill('row 1'),Array(17).fill('row 2')]);
 const context={freezerTrialTab_:()=>active,freezerTrialHeaders_:()=>headers,SpreadsheetApp:{flush(){}},Utilities:{DigestAlgorithm:{SHA_256:'sha256'},Charset:{UTF_8:'utf8'},computeDigest:(a,s)=>Array.from(crypto.createHash('sha256').update(s).digest())}};
 vm.createContext(context);vm.runInContext(source,context);
 return {map,p,active,sheets,context,run:(c=cfg)=>context.freezerContinueExpiredTrialLocked_(p,c,now),stats:()=>({copied,clears})};
}
test('rollover preserves rows and alert latch while changing only cycle',()=>{
 const h=harness();assert.equal(h.run(),'CYCLE_CONTINUED_ADVISORY');assert.equal(h.active.rows.length,1);assert.equal(h.sheets.values().next().value.rows.length,3);assert.deepEqual(h.stats(),{copied:1,clears:1});const next=JSON.parse(h.map.get('FREEZER_TRIAL_CONTROL_V1'));assert.equal(next.ends-next.started,259200000);assert.equal(next.threshold,79);assert.equal(h.map.get('FREEZER_TRIAL_ALERT_V1'),'preserved');
});
test('no destructive operation before matching archive',()=>{const h=harness({badArchive:true});assert.equal(h.run(),'CYCLE_ARCHIVE_MISMATCH');assert.equal(h.active.rows.length,3);assert.equal(h.stats().clears,0);});
test('lease, renewal, feature and capacity guards',()=>{let h=harness();assert.equal(h.run({...cfg,lease:{id:'busy',until:now+1}}),'CYCLE_LEASE_OR_TIME_REVIEW');h.map.set('FREEZER_RENEWAL_INTENT_V1','pending');assert.equal(h.run(),'CYCLE_RENEWAL_REVIEW');h.map.delete('FREEZER_RENEWAL_INTENT_V1');h.map.delete('FREEZER_TRIAL_AUTO_CONTINUE_V1');assert.equal(h.run(),'CYCLE_DISABLED');h=harness({grid:865});assert.equal(h.run(),'CYCLE_GRID_CAPACITY');assert.equal(h.stats().copied,0);});
test('repeat after archive verified reuses same copy',()=>{const h=harness({failClear:true});assert.equal(h.run(),'CYCLE_REVIEW_REQUIRED');assert.equal(h.stats().copied,1);assert.equal(JSON.parse(h.map.get('FREEZER_TRIAL_CYCLE_JOURNAL_V1')).phase,'ARCHIVE_VERIFIED');assert.equal(h.run(),'CYCLE_REVIEW_REQUIRED');assert.equal(h.stats().copied,1);});
test('preexisting archive collision never clears data',()=>{const h=harness();h.sheets.set('Camera Trial Archive '+cfg.started,h.active);assert.equal(h.run(),'CYCLE_ARCHIVE_MISMATCH');assert.equal(h.stats().clears,0);});
