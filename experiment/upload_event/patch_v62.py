"""Patch a private copy of exact V62; never deploy or copy its contents into Git."""
import pathlib,sys
p=pathlib.Path(sys.argv[1]);s=p.read_text()
def once(a,b):
 global s
 assert s.count(a)==1, ("missing/ambiguous anchor",a[:80],s.count(a))
 s=s.replace(a,b)
assert "function doPost(" not in s
once("function freezerIntegratedCheck_(writeTrial,trialRunId,manual,writeMainAdvisory) {",
     "function freezerIntegratedCheck_(writeTrial,trialRunId,manual,writeMainAdvisory,event) {")
once("    if(trial&&trial.getLastRow()>=1001)throw Error('TRIAL_LOG_LIMIT_REACHED');",
"""    if(event){
      if(writeMainAdvisory!==true||writeTrial||trialRunId||!mainAdvisory||
          p.getProperty('FREEZER_EVENT_ADVISORY_ENABLED_V1')!=='1'||
          p.getProperty('FREEZER_MAIN_ADVISORY_MONITORING_V1')!=='1')return 'EVENT_RETRY';
      var existingEvent=cwEventExisting_(mainAdvisory,event,Date.now());
      if(existingEvent)return existingEvent;
      var eventAge=Math.floor(Date.now()/1000)-event.captured_at;
      if(eventAge>120||eventAge< -10)return 'EVENT_EXPIRED';
    }
    if(trial&&trial.getLastRow()>=1001)throw Error('TRIAL_LOG_LIMIT_REACHED');""")
once("    if(wantsSnapshot)request.include_snapshot=true;",
"""    if(event)request.expected_fingerprint=event.fingerprint;
    if(wantsSnapshot)request.include_snapshot=true;""")
once("      outcome(null,delivery.reason);return delivery.reason;",
     "      if(event)return 'EVENT_RETRY';\n      outcome(null,delivery.reason);return delivery.reason;")
once("    if(d.status!=='INTEGRATED_CHECK_COMPLETE') {",
"""    if(event&&d.status!=='INTEGRATED_CHECK_COMPLETE')return 'EVENT_RETRY';
    if(event&&(d.capture_source!=='HOME_ASSISTANT'||d.fingerprint!==event.fingerprint||
               d.captured_at!==event.captured_at))throw Error('EVENT_FRAME_MISMATCH');
    if(d.status!=='INTEGRATED_CHECK_COMPLETE') {""")
once("    freezerRecheckReceiptFreshness_(d,Date.now());",
"""    freezerRecheckReceiptFreshness_(d,Date.now());
    if(event){
      if(!cwParseRelaxedAdvisory_(d,Date.now()))return 'EVENT_NO_ADVISORY';
      var written=cwRecordRelaxedAdvisory_(mainAdvisory,d,true);
      if(!written)return cwEventExisting_(mainAdvisory,event,Date.now())||'EVENT_RETRY';
      SpreadsheetApp.flush();
      var evtClock=d.diagnostics&&d.diagnostics.clock_candidate;
      if(evtClock&&(!previous||Date.parse(evtClock)>Date.parse(previous)))
        p.setProperty('FREEZER_ADVISORY_CLOCK_V1',evtClock);
      if(wantsSnapshot){
        try{freezerPublishTrialSnapshot_(p,d);}catch(e){console.log('EVENT_SNAPSHOT_NOT_PUBLISHED');}
      }
      return 'EVENT_RECORDED';
    }""")
once("try{cwRecordRelaxedAdvisory_(mainAdvisory,d);}",
     "try{cwRecordRelaxedAdvisory_(mainAdvisory,d,true);}")
once("function cwRecordRelaxedAdvisory_(trialTab, d) {","function cwRecordRelaxedAdvisory_(trialTab, d, mainOnly) {")
once("  var last = tab.getLastRow();\n\n  if (last > 1) {",
"""  if(mainOnly===true&&PropertiesService.getScriptProperties().getProperty('FREEZER_EVENT_ADVISORY_ENABLED_V1')==='1'&&
      cwEventExisting_(tab,{fingerprint:a.fingerprint},a.receivedAt))return false;
  var last = tab.getLastRow();
  if (last > 1) {""")
p.write_text(s)

