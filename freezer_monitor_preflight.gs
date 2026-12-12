// Read-only experimental preflight. No camera requests, trigger or log writes.
// Trigger count refers only to triggers visible to the executing user.
// Full-trial capacity is a conservative additional observation, not restart authorization.
function freezerMonitoringPreflightPolicy_(s,now){
  const validTime=x=>Number.isSafeInteger(x)&&x>=0;
  if(!s||!validTime(now))return {status:'PREFLIGHT_INPUT_INVALID',activationAuthorized:false};
  const control=s.control;
  const trialState=control===null?'INACTIVE':control&&control.active===true&&validTime(control.ends)?(now>=control.ends?'EXPIRED':'ACTIVE'):'UNKNOWN';
  const lastRow=Number.isSafeInteger(s.lastRow)&&s.lastRow>=1?s.lastRow:null;
  const gridRows=Number.isSafeInteger(s.gridRows)&&s.gridRows>=1?s.gridRows:null;
  const rowState=lastRow!==null&&gridRows!==null&&lastRow<=gridRows;
  const logicalRemaining=rowState?Math.max(0,1001-lastRow):null;
  const gridRemaining=rowState?Math.max(0,gridRows-lastRow):null;
  const available=rowState?Math.min(logicalRemaining,gridRemaining):null;
  const leaseState=control===null?'NONE':!control||control.lease===undefined?'UNKNOWN':control.lease===null?'NONE':validTime(control.lease.until)?(control.lease.until>now?'ACTIVE':'RECONCILIATION_REQUIRED'):'UNKNOWN';
  const ownedTriggerCount=Number.isSafeInteger(s.ownedTriggerCount)&&s.ownedTriggerCount>=0?s.ownedTriggerCount:null;
  const review=s.renewalReview===true?true:s.renewalReview===false?false:null;
  return {status:'PREFLIGHT_COMPLETE',trialState,leaseState,ownedTriggerCount,renewalReview:review,lastRow,gridRows,logicalRemaining,gridRemaining,availableRows:available,requiredRows:865,fullTrialCapacity:rowState&&lastRow<=136&&available>=865,activationAuthorized:false};
}

function freezerMonitoringPreflight(){
  var lock=LockService.getScriptLock();
  if(!lock.tryLock(1000))return {status:'MONITOR_BUSY',activationAuthorized:false};
  try{
    var p=PropertiesService.getScriptProperties(),cfg,last=null,max=null,count=null,review=null;
    try{cfg=freezerReadTrialControl_(p);}catch(e){cfg=undefined;}
    try{var tab=freezerTrialTab_(false);last=tab.getLastRow();max=tab.getMaxRows();}catch(e){}
    try{count=ScriptApp.getProjectTriggers().filter(function(t){return t.getHandlerFunction()==='freezerScheduledTrialTick';}).length;}catch(e){}
    try{review=!!p.getProperty('FREEZER_RENEWAL_INTENT_V1');}catch(e){}
    return freezerMonitoringPreflightPolicy_({control:cfg,lastRow:last,gridRows:max,ownedTriggerCount:count,renewalReview:review},Date.now());
  }finally{lock.releaseLock();}
}
