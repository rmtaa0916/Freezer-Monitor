// Experimental read-only migration audit in the capture project.
// Requires separately configured private archive and new-log targets.
// Never creates files, copies data, switches spreadsheet IDs or schedules monitoring.
function freezerArchiveMigrationEvidence(){
  var blocked=function(reason){return {status:'BLOCKED',reason:reason,writeAuthorized:false,activationAuthorized:false};};
  var lock=LockService.getScriptLock();
  if(!lock.tryLock(1000))return blocked('MONITOR_BUSY');
  try{
    var p=PropertiesService.getScriptProperties();
    var ids=[p.getProperty('FREEZER_TRIAL_SPREADSHEET_ID'),p.getProperty('FREEZER_ARCHIVE_REVIEW_TARGET_ID'),p.getProperty('FREEZER_NEXT_LOG_REVIEW_TARGET_ID')];
    if(ids.some(function(x){return typeof x!=='string'||! /^[A-Za-z0-9_-]{10,100}$/.test(x);})||new Set(ids).size!==3)return blocked('MIGRATION_TARGETS_INVALID');
    if(freezerReadTrialControl_(p)!==null||p.getProperty('FREEZER_RENEWAL_INTENT_V1')||
      ScriptApp.getProjectTriggers().some(function(t){return t.getHandlerFunction()==='freezerScheduledTrialTick';}))
      return blocked('MONITOR_STATE_REVIEW_REQUIRED');
    var headers=freezerTrialHeaders_();
    var before=freezerArchiveReadTarget_(ids[0],headers);
    var archive=freezerArchiveReadTarget_(ids[1],headers);
    var after=freezerArchiveReadTarget_(ids[0],headers);
    var next=freezerArchiveReadTarget_(ids[2],headers);
    var evidence=freezerVerifyArchiveReadback_({sourceId:ids[0],archiveId:ids[1],sourcePrivate:true,distinctPrivateTarget:true,
      headers:headers,before:before,archive:archive,after:after},freezerArchiveSha256_);
    if(!evidence.readbackVerified)return blocked(evidence.reason);
    var empty=freezerArchiveSnapshotEvidence_(next.values,next.formulas,headers);
    if(empty.status!=='CANONICAL'||empty.rowCount!==1||next.gridRows<1001||!freezerFullTrialCapacity_(1,next.gridRows))
      return blocked('NEXT_LOG_NOT_EMPTY_OR_INSUFFICIENT');
    // Re-read the original after checking the proposed next log.
    var final=freezerArchiveReadTarget_(ids[0],headers);
    var finalEvidence=freezerVerifyArchiveReadback_({sourceId:ids[0],archiveId:ids[1],sourcePrivate:true,distinctPrivateTarget:true,
      headers:headers,before:before,archive:archive,after:final},freezerArchiveSha256_);
    if(!finalEvidence.readbackVerified)return blocked(finalEvidence.reason);
    return {status:'MIGRATION_STORAGE_VERIFIED_REVIEW_REQUIRED',historicalDataRows:evidence.rowCount-1,
      historicalDigest:evidence.sourceDigest,newLogGridRows:next.gridRows,sourceUnchanged:true,archiveVerified:true,
      nextLogEmpty:true,ownedTriggerCount:0,writeAuthorized:false,activationAuthorized:false,
      note:'Receipt reconciliation, history access, session health and separate owner decision remain required.'};
  }catch(e){
    var known=['MIGRATION_TARGET_NOT_PRIVATE','MIGRATION_TARGET_SCHEMA_INVALID','MIGRATION_TARGET_SHAPE_INVALID'];
    return blocked(known.indexOf(e.message)>=0?e.message:'MIGRATION_EVIDENCE_UNAVAILABLE');
  }finally{lock.releaseLock();}
}
function freezerArchiveReadTarget_(id,headers){
  var f=DriveApp.getFileById(id);
  if(f.isTrashed()||f.getSharingAccess()!==DriveApp.Access.PRIVATE||f.getEditors().length||f.getViewers().length)
    throw Error('MIGRATION_TARGET_NOT_PRIVATE');
  var tab=SpreadsheetApp.openById(id).getSheetByName('Camera Trial - UNVALIDATED');
  if(!tab||tab.getLastColumn()!==headers.length)throw Error('MIGRATION_TARGET_SCHEMA_INVALID');
  var last=tab.getLastRow(),grid=tab.getMaxRows();
  if(!Number.isSafeInteger(last)||last<1||last>1001||!Number.isSafeInteger(grid)||grid<last)
    throw Error('MIGRATION_TARGET_SHAPE_INVALID');
  var range=tab.getRange(1,1,last,headers.length),values=range.getValues(),formulas=range.getFormulas();
  if(!values.length||values.length!==last||JSON.stringify(values[0])!==JSON.stringify(headers))throw Error('MIGRATION_TARGET_SCHEMA_INVALID');
  return {values:values,formulas:formulas,gridRows:grid};
}
