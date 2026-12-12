// Experimental planning policy only. No Apps Script service calls or mutation.
// Hashes must be computed independently over complete canonical archival content;
// this planner does not itself prove a caller's evidence or authorize activation.
function freezerPlanLogRotation_(s){
  const result=(status,reason,extra={})=>Object.assign({status,reason,activationAuthorized:false,writeAuthorized:false,deleteHistoricalRows:false,targetMinimumGridRows:1001,targetInitialDataRows:0},extra);
  const int=x=>Number.isSafeInteger(x);
  const digest=x=>typeof x==='string'&&/^[a-f0-9]{64}$/.test(x);
  if(!s||!int(s.lastRow)||s.lastRow<1||!int(s.gridRows)||s.gridRows<s.lastRow||!digest(s.sourceDigest)||s.schemaVerified!==true)
    return result('BLOCKED','SOURCE_EVIDENCE_INVALID');
  const counts={historicalDataRows:s.lastRow-1,remainingPhysicalRows:s.gridRows-s.lastRow,remainingLogicalRows:Math.max(0,1001-s.lastRow)};
  if(s.trialState!=='INACTIVE'||s.leaseState!=='NONE'||s.ownedTriggerCount!==0||s.renewalReview!==false||s.receiptsReconciled!==true)
    return result('BLOCKED','MONITOR_STATE_REVIEW_REQUIRED',counts);
  // This is deliberately an owner-review plan, not an executable rollover.
  // No activation, property updates, spreadsheet mutation or archival deletion.
  if(s.lastRow<=136&&Math.min(counts.remainingPhysicalRows,counts.remainingLogicalRows)>=865)
    return result('CAPACITY_AVAILABLE','NO_ROTATION_NEEDED',counts);
  if(s.archive==null)return result('ARCHIVE_REQUIRED','PRESERVE_COMPLETE_HISTORICAL_LOG',counts);
  const a=s.archive;
  if(a.distinctPrivateTarget!==true||a.schemaVerified!==true||a.rowCount!==s.lastRow||a.sourceDigest!==s.sourceDigest||a.readbackDigest!==s.sourceDigest||a.readbackVerified!==true)
    return result('BLOCKED','ARCHIVE_VERIFICATION_FAILED',counts);
  if(s.currentSourceDigest!==s.sourceDigest)
    return result('BLOCKED','SOURCE_CHANGED_SINCE_ARCHIVAL',counts);
  return result('OWNER_REVIEW_READY','ARCHIVE_VERIFIED_NEW_EMPTY_LOG_REQUIRED',Object.assign(counts,{retainOriginalArchive:true,requireSeparateApprovedInstallation:true,requireHistoryIntegrationReview:true}));
}
