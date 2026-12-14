// Opt-in 72-hour advisory cycle rollover. Caller holds the existing script lock.
// No capture, session renewal, new trigger, alert reset or external sharing here.
function freezerCycleCapacity_(last,grid){
  return Number.isSafeInteger(last)&&Number.isSafeInteger(grid)&&last>=1&&
    last<=136&&grid-last>=865&&1001-last>=865;
}
function freezerCycleLogSnapshot_(tab){
  var last=tab.getLastRow(),cols=tab.getLastColumn();
  if(last<1||last>1001||cols!==17)throw Error('CYCLE_SCHEMA_OR_CAPACITY');
  var range=tab.getRange(1,1,last,17),values=range.getValues(),formulas=range.getFormulas(),notes=range.getNotes();
  if(JSON.stringify(values[0])!==JSON.stringify(freezerTrialHeaders_())||
     formulas.some(function(row){return row.some(function(cell){return !!cell;});}))
    throw Error('CYCLE_SCHEMA_OR_FORMULA_REVIEW');
  var raw=JSON.stringify([values,formulas,notes]);
  var digest=Utilities.computeDigest(Utilities.DigestAlgorithm.SHA_256,raw,Utilities.Charset.UTF_8)
    .map(function(x){return ('0'+(x&255).toString(16)).slice(-2);}).join('');
  return {rows:last,digest:digest};
}
function freezerCycleSame_(snapshot,j){
  return snapshot.rows===j.rows&&snapshot.digest===j.digest;
}
function freezerCycleNextConfig_(cfg,now){
  if(!cfg||cfg.active!==true||!Number.isFinite(now)||now<cfg.ends||cfg.lease!==null)
    throw Error('CYCLE_NOT_ELIGIBLE');
  return Object.assign({},cfg,{started:now,ends:now+259200000,nextAllowed:now,lease:null});
}
function freezerContinueExpiredTrialLocked_(p,cfg,now){
  if(p.getProperty('FREEZER_TRIAL_AUTO_CONTINUE_V1')!=='1')return 'CYCLE_DISABLED';
  if(!cfg||cfg.active!==true||now<cfg.ends||cfg.lease!==null)return 'CYCLE_LEASE_OR_TIME_REVIEW';
  if(p.getProperty('FREEZER_RENEWAL_INTENT_V1'))return 'CYCLE_RENEWAL_REVIEW';
  if(p.getProperty('FREEZER_TRIAL_SPREADSHEET_ID')!==cfg.spreadsheetId)return 'CYCLE_CONFIG_CHANGED';
  var key='FREEZER_TRIAL_CYCLE_JOURNAL_V1';
  try{
    var tab=freezerTrialTab_(false),ss=tab.getParent(),source=freezerCycleLogSnapshot_(tab);
    if(!freezerCycleCapacity_(1,tab.getMaxRows()))return 'CYCLE_GRID_CAPACITY';
    var raw=p.getProperty(key),j=raw?JSON.parse(raw):null;
    if(j&&j.started!==cfg.started){
      if(j.phase==='COMMIT_INTENT'&&j.nextStarted===cfg.started){p.deleteProperty(key);j=null;}
      else return 'CYCLE_PRIOR_JOURNAL_REVIEW';
    }
    if(!j){
      j={v:1,started:cfg.started,sheetId:tab.getSheetId(),rows:source.rows,digest:source.digest,
         name:'Camera Trial Archive '+String(cfg.started),phase:'PREPARED'};
      p.setProperty(key,JSON.stringify(j));
    }
    if(j.v!==1||j.sheetId!==tab.getSheetId()||j.name!=='Camera Trial Archive '+String(cfg.started)||
       !Number.isInteger(j.rows)||j.rows<1||j.rows>1001||! /^[a-f0-9]{64}$/.test(j.digest)||
       ['PREPARED','ARCHIVE_VERIFIED','COMMIT_INTENT'].indexOf(j.phase)<0)return 'CYCLE_JOURNAL_INVALID';
    var archive=ss.getSheetByName(j.name);
    if(!archive){
      if(j.phase!=='PREPARED'||!freezerCycleSame_(source,j))return 'CYCLE_SOURCE_OR_ARCHIVE_CHANGED';
      archive=ss.insertSheet(j.name,{template:tab});
      SpreadsheetApp.flush();
    }
    if(archive.getSheetId()===tab.getSheetId()||!freezerCycleSame_(freezerCycleLogSnapshot_(archive),j))
      return 'CYCLE_ARCHIVE_MISMATCH';
    if(j.phase==='PREPARED'){
      if(!freezerCycleSame_(freezerCycleLogSnapshot_(tab),j))return 'CYCLE_SOURCE_CHANGED';
      j.phase='ARCHIVE_VERIFIED';p.setProperty(key,JSON.stringify(j));
    }
    // Journal must already attest to the independent tab before any content removal.
    source=freezerCycleLogSnapshot_(tab);
    if(freezerCycleSame_(source,j)&&j.rows>1){
      if(j.phase==='COMMIT_INTENT')return 'CYCLE_UNEXPECTED_SOURCE_RESTORED';
      var data=tab.getRange(2,1,j.rows-1,17);
      data.clearContent();data.clearNote();SpreadsheetApp.flush();
    }else if(source.rows!==1)return 'CYCLE_SOURCE_CHANGED_OR_PARTIAL';
    if(freezerCycleLogSnapshot_(tab).rows!==1||!freezerCycleCapacity_(1,tab.getMaxRows())||
       !freezerCycleSame_(freezerCycleLogSnapshot_(archive),j))return 'CYCLE_READBACK_FAILED';
    var next=freezerCycleNextConfig_(cfg,now);
    j.phase='COMMIT_INTENT';j.nextStarted=next.started;p.setProperty(key,JSON.stringify(j));
    p.setProperty('FREEZER_TRIAL_CONTROL_V1',JSON.stringify(next));
    p.deleteProperty(key);
    // Existing alert/visibility, cooldown, session and threshold properties remain untouched.
    return 'CYCLE_CONTINUED_ADVISORY';
  }catch(e){return 'CYCLE_REVIEW_REQUIRED';}
}

// Explicit operator opt-in; never starts or replaces a scheduler.
function freezerEnableCycleContinuation(){
  var lock=LockService.getScriptLock();
  if(!lock.tryLock(10000))return {status:'MONITOR_BUSY',enabled:false};
  try{
    var p=PropertiesService.getScriptProperties(),cfg=freezerReadTrialControl_(p),now=Date.now();
    if(!cfg||now>=cfg.ends)return {status:'ACTIVE_TRIAL_REQUIRED',enabled:false};
    if(p.getProperty('FREEZER_TRIAL_CYCLE_JOURNAL_V1')||p.getProperty('FREEZER_RENEWAL_INTENT_V1'))
      return {status:'PENDING_JOURNAL_REVIEW',enabled:false};
    var n=ScriptApp.getProjectTriggers().filter(function(t){return t.getHandlerFunction()==='freezerScheduledTrialTick';}).length;
    if(n!==1)return {status:'SCHEDULER_COUNT_REVIEW',enabled:false,trigger_count:n};
    if(p.getProperty('FREEZER_TRIAL_SPREADSHEET_ID')!==cfg.spreadsheetId)
      return {status:'CYCLE_CONFIG_CHANGED',enabled:false};
    var tab=freezerTrialTab_(false);
    freezerCycleLogSnapshot_(tab);
    if(!freezerCycleCapacity_(1,tab.getMaxRows()))return {status:'CYCLE_GRID_CAPACITY',enabled:false};
    p.setProperty('FREEZER_TRIAL_AUTO_CONTINUE_V1','1');
    return {status:'CYCLE_CONTINUATION_ENABLED',enabled:p.getProperty('FREEZER_TRIAL_AUTO_CONTINUE_V1')==='1',
      trigger_count:n,cycle_end_utc:new Date(cfg.ends).toISOString(),production_validated:false};
  }finally{lock.releaseLock();}
}
