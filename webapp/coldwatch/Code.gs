/** Dedicated READ-ONLY dashboard project. Do not add to the capture project. */
function doGet() {
  authorizeViewer_();
  return HtmlService.createHtmlOutputFromFile('Index').setTitle('Freezer Monitoring')
    .addMetaTag('viewport','width=device-width, initial-scale=1');
}
function getFreezerDashboard() {
  try {authorizeViewer_();}catch(e){throw Error('DASHBOARD_ACCESS_DENIED');}
  return readDashboardData_();
}
/** Read header and most recent appended observations; no writes. */
function readDashboardRecentRows_(sheet){
  var last=sheet.getLastRow(), max=sheet.getMaxRows();
  if(!Number.isSafeInteger(last)||!Number.isSafeInteger(max)||last<1||last>max)
    throw Error('DASHBOARD_LOG_READ_FAILED');
  var count=Math.min(1000,last-1);
  var header=sheet.getRange(1,1,1,17).getValues()[0];
  var data=count?sheet.getRange(last-count+1,1,count,17).getValues():[];
  return {header:header,rows:data,truncated:last-1>count};
}

function readDashboardData_() {
  var p=PropertiesService.getScriptProperties();
  var id=p.getProperty('DASHBOARD_SPREADSHEET_ID');
  var raw=p.getProperty('DASHBOARD_THRESHOLD');
  if(!id||!/^[A-Za-z0-9_-]{10,100}$/.test(id)||!raw||!/^[0-9]{1,2}$/.test(raw))throw Error('DASHBOARD_CONFIGURATION_REQUIRED');
  // Built-in SpreadsheetApp: no Advanced Google Sheets service is required.
  var sheet;
  try{sheet=SpreadsheetApp.openById(id).getSheetByName('Camera Trial - UNVALIDATED');}
  catch(e){console.log('DASHBOARD_METADATA_READ_FAILED');throw Error('DASHBOARD_METADATA_READ_FAILED');}
  if(!sheet)throw Error('DASHBOARD_TRIAL_TAB_MISSING');
  var recent;
  try{
    recent=readDashboardRecentRows_(sheet);
  }catch(e){console.log('DASHBOARD_LOG_READ_FAILED');throw Error('DASHBOARD_LOG_READ_FAILED');}
  var expected=['Received UTC','Camera timestamp candidate','Frame age seconds','Fingerprint','Capture status','Alignment status','Alignment score','Clock status','Digit status','Visibility state','Advisory magnitude (NOT VALIDATED)','Session revision','Manual reference magnitude','Reviewer notes','Raw digit candidate (NOT VALIDATED)','Trial alert simulation','Diagnostic reason'];
  var headers=recent.header;
  if(JSON.stringify(headers)!==JSON.stringify(expected))throw Error('DASHBOARD_LOG_SCHEMA_MISMATCH');
  // Bounded read, no writes. The newest 1,000 observations are displayed.
  var rows=recent.rows.map(normalizeDashboardRow_).filter(function(r){return r!==null;}).sort(function(a,b){return a.time-b.time;});
  var snapshot=null;try{snapshot=readDashboardSnapshot_(p,rows);}catch(e){/* image unavailable; telemetry still works */}
  return {version:1,snapshot:snapshot,generatedAt:Date.now(),threshold:Number(raw),intervalMinutes:5,rows:rows,source:'private-sheet',truncated:recent.truncated};
}
function isDashboardOwner_(){
  var owner=(PropertiesService.getScriptProperties().getProperty('DASHBOARD_OWNER_EMAIL')||'').trim().toLowerCase();
  var active=(Session.getActiveUser().getEmail()||'').trim().toLowerCase();
  return !!owner&&active===owner;
}
function authorizeOwner_(){
  if(!isDashboardOwner_())throw Error('Dashboard access denied.');
}
function authorizeViewer_(){
  var p=PropertiesService.getScriptProperties();
  var owner=(p.getProperty('DASHBOARD_OWNER_EMAIL')||'').trim().toLowerCase();
  var mode=(p.getProperty('DASHBOARD_ACCESS_MODE')||'OWNER_ONLY').trim();
  if(mode==='OWNER_ONLY'){authorizeOwner_();return;}
  // Explicit public read-only mode: anonymous viewers have no active email.
  // Only the configured deployment owner may execute the underlying reads.
  var effective=(Session.getEffectiveUser().getEmail()||'').trim().toLowerCase();
  if(mode!=='PUBLIC'||!owner||effective!==owner)throw Error('Dashboard access denied.');
}
function normalizeDashboardRow_(r){
  var t=typeof r[0]==='string'?Date.parse(r[0]):r[0] instanceof Date?r[0].getTime():NaN;
  if(!Number.isFinite(t))return null;
  var number=function(v,min,max){return typeof v==='number'&&Number.isFinite(v)&&v>=min&&v<=max?v:null;};
  var status=function(v){return typeof v==='string'&&/^[A-Z_]{1,64}$/.test(v)?v:'UNAVAILABLE';};
  var visibility=status(r[9]),magnitude=number(r[10],0,99);
  var clock=r[1] instanceof Date&&!isNaN(r[1].getTime())?Utilities.formatDate(r[1],'Asia/Manila',"yyyy-MM-dd'T'HH:mm:ssXXX"):typeof r[1]==='string'&&/^\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d\+08:00$/.test(r[1])?r[1]:null;
  var eventAllowed=/^(WOULD_ALERT_AT_OR_BELOW_THRESHOLD|WOULD_ALERT_BELOW_THRESHOLD|WOULD_ALERT_MONITORING_LOSS|WOULD_REPORT_MONITORING_RESTORED|WOULD_REPORT_THRESHOLD_RECOVERED|ADVISORY_EMAIL_[A-Z_]+|HEALTH_EMAIL_[A-Z_]+)$/;
  var events=typeof r[15]==='string'?r[15].split(' | ').filter(function(v){return eventAllowed.test(v);}).slice(0,10):[];
  return {time:t,clock:clock,fingerprint:typeof r[3]==='string'&&/^[a-f0-9]{16}$/.test(r[3])?r[3]:null,age:number(r[2],-10,1000000),capture:status(r[4]),alignment:status(r[5]),score:number(r[6],0,1),clockStatus:status(r[7]),digit:status(r[8]),visibility:visibility,
    value:visibility==='AVAILABLE_ADVISORY'&&Number.isInteger(magnitude)?magnitude:null,revision:number(r[11],1,2147483647),events:events,reason:status(r[16])};
}

// Optional dashboard snapshot, read from one pre-existing private JPEG.
function readDashboardSnapshot_(p,rows){
  var id=p.getProperty('DASHBOARD_SNAPSHOT_FILE_ID');
  if(!id||!/^[A-Za-z0-9_-]{10,100}$/.test(id))return null;
  var f=DriveApp.getFileById(id);
  if(f.isTrashed()||f.getMimeType()!=='image/jpeg'||f.getName()!=='Freezer-calibration-latest.jpg'||f.getSharingAccess()!==DriveApp.Access.PRIVATE||f.getEditors().length||f.getViewers().length)return null;
  if(f.getSize()<4||f.getSize()>1000000)return null;
  var b=f.getBlob().getBytes();
  if(b.length<4||b.length>1000000||(b[0]&255)!==255||(b[1]&255)!==216||(b[b.length-2]&255)!==255||(b[b.length-1]&255)!==217)return null;
  var fp=Utilities.computeDigest(Utilities.DigestAlgorithm.SHA_256,b).map(function(x){return ('0'+(x&255).toString(16)).slice(-2);}).join('').slice(0,16);
  var matched=rows.filter(function(r){return r.fingerprint===fp&&r.capture==='INTEGRATED_CHECK_COMPLETE';}).pop();
  var captured=matched&&matched.clock?Date.parse(matched.clock):null;
  var latest=rows.length?rows[rows.length-1]:null;
  return {base64:Utilities.base64Encode(b),fingerprint:fp,updatedAt:f.getLastUpdated().getTime(),captureAt:Number.isFinite(captured)?captured:null,matched:!!matched,loggedAt:matched?matched.time:null,latest:!!matched&&!!latest&&matched.time===latest.time&&latest.fingerprint===fp,clockOk:!!matched&&matched.clockStatus==='CLOCK_AGE_CANDIDATE_OK'};
}

// Run manually in the dashboard project editor. No sheet or camera writes.
function testDashboardConnection(){
  authorizeOwner_();
  try {
    var d=getFreezerDashboard();
    var latest=d.rows.length?d.rows[d.rows.length-1]:null;
    console.log('DASHBOARD_SYNC_OK rows='+d.rows.length+' latest_utc='+(latest?new Date(latest.time).toISOString():'NONE')+' snapshot='+(d.snapshot?'AVAILABLE':'UNAVAILABLE'));
  }catch(e){
    var allowed=['DASHBOARD_ACCESS_DENIED','DASHBOARD_CONFIGURATION_REQUIRED','DASHBOARD_METADATA_READ_FAILED','DASHBOARD_TRIAL_TAB_MISSING','DASHBOARD_LOG_READ_FAILED','DASHBOARD_LOG_SCHEMA_MISMATCH'];
    var code=allowed.indexOf(e.message)>=0?e.message:'DASHBOARD_UNEXPECTED_ERROR';
    console.log('DASHBOARD_SYNC_FAILED '+code);throw Error(code);
  }
}

// Manual read-only diagnostic; use the configured ID without embedding private IDs in GitHub.
function diagnoseSpreadsheetAccess() {
  authorizeOwner_();
  var id=(PropertiesService.getScriptProperties().getProperty('DASHBOARD_SPREADSHEET_ID')||'').trim();
  if(!/^[A-Za-z0-9_-]{10,100}$/.test(id))throw Error('DASHBOARD_SPREADSHEET_ID_INVALID');
  console.log('SPREADSHEET_ID_CONFIGURED=true length='+id.length);
  console.log('SPREADSHEET_ID_SUFFIX='+id.slice(-6));
  console.log('OPENING_SPREADSHEET');
  // Deliberately allow Google's original exception to reach the private execution log.
  var ss=SpreadsheetApp.openById(id);
  console.log('SPREADSHEET_CONNECTED');
  console.log('NAME='+ss.getName());
  var sheet=ss.getSheetByName('Camera Trial - UNVALIDATED');
  console.log('TAB_FOUND='+!!sheet);
  if(!sheet)throw Error('DASHBOARD_TRIAL_TAB_MISSING');
  console.log('LOG_ROWS='+Math.max(0,sheet.getLastRow()-1));
}
