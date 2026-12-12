// Dedicated read-only dashboard project. Owner-only history endpoint.
// Does not affect getFreezerDashboard(), its public access, live health, or snapshot freshness.
function getFreezerArchivedHistory(){
  authorizeOwner_();
  var p=PropertiesService.getScriptProperties(),active=p.getProperty('DASHBOARD_SPREADSHEET_ID');
  var raw=p.getProperty('DASHBOARD_VERIFIED_ARCHIVES_V1');
  if(!raw)return {status:'NO_ARCHIVES_CONFIGURED',rows:[],archiveCount:0,liveEvidence:false};
  if(typeof raw!=='string'||raw.length>4096||!active||! /^[A-Za-z0-9_-]{10,100}$/.test(active))throw Error('ARCHIVE_CONFIG_INVALID');
  var list;
  try{list=JSON.parse(raw);}catch(e){throw Error('ARCHIVE_CONFIG_INVALID');}
  if(!Array.isArray(list)||list.length<1||list.length>3)throw Error('ARCHIVE_CONFIG_INVALID');
  var expected=['Received UTC','Camera timestamp candidate','Frame age seconds','Fingerprint','Capture status','Alignment status','Alignment score','Clock status','Digit status','Visibility state','Advisory magnitude (NOT VALIDATED)','Session revision','Manual reference magnitude','Reviewer notes','Raw digit candidate (NOT VALIDATED)','Trial alert simulation','Diagnostic reason'];
  var seen={},rows=[],lastEnd=null;
  for(var i=0;i<list.length;i++){
    var x=list[i];
    if(!x||Object.keys(x).sort().join(',')!=='id,rowCount,sha256'||
      typeof x.id!=='string'||! /^[A-Za-z0-9_-]{10,100}$/.test(x.id)||x.id===active||seen[x.id]||
      !Number.isSafeInteger(x.rowCount)||x.rowCount<1||x.rowCount>1001||typeof x.sha256!=='string'||! /^[a-f0-9]{64}$/.test(x.sha256))
      throw Error('ARCHIVE_CONFIG_INVALID');
    seen[x.id]=true;
    var f=DriveApp.getFileById(x.id);
    if(f.isTrashed()||f.getSharingAccess()!==DriveApp.Access.PRIVATE||f.getEditors().length||f.getViewers().length)throw Error('ARCHIVE_NOT_PRIVATE');
    var tab=SpreadsheetApp.openById(x.id).getSheetByName('Camera Trial - UNVALIDATED');
    if(!tab||tab.getLastRow()!==x.rowCount||tab.getMaxRows()<x.rowCount||tab.getLastColumn()!==17)throw Error('ARCHIVE_SHAPE_MISMATCH');
    var range=tab.getRange(1,1,x.rowCount,17),values=range.getValues(),formulas=range.getFormulas();
    var ev=dashboardArchiveCanonical_(values,formulas,expected);
    if(dashboardArchiveDigest_(ev)!==x.sha256)throw Error('ARCHIVE_DIGEST_MISMATCH');
    // Only the existing normalized dashboard projection is returned; no raw reviewer notes or IDs.
    var current=values.slice(1).map(normalizeDashboardRow_);
    if(current.some(function(r){return r===null;}))throw Error('ARCHIVE_TIMESTAMP_INVALID');
    for(var j=0;j<current.length;j++){
      var r=current[j];
      if(lastEnd!==null&&r.time<=lastEnd)throw Error('ARCHIVE_TIME_ORDER_REVIEW_REQUIRED');
      lastEnd=r.time;
      r.historical=true;
      rows.push(r);
    }
  }
  return {status:'ARCHIVE_HISTORY_VERIFIED',rows:rows,archiveCount:list.length,liveEvidence:false};
}

// Identical typed canonical encoding to freezerArchiveSnapshotEvidence_ in the capture project.
// Kept separate because the dashboard is a dedicated read-only Apps Script project.
function dashboardArchiveCanonical_(values,formulas,headers){
  if(!Array.isArray(values)||!Array.isArray(formulas)||values.length<1||values.length>1001||formulas.length!==values.length)throw Error('ARCHIVE_SHAPE_MISMATCH');
  var rows=[];
  for(var r=0;r<values.length;r++){
    var row=values[r],formula=formulas[r];
    if(!Array.isArray(row)||row.length!==17||!Array.isArray(formula)||formula.length!==17)throw Error('ARCHIVE_SHAPE_MISMATCH');
    if(formula.some(function(v){return v!=='';}))throw Error('ARCHIVE_FORMULA_REVIEW_REQUIRED');
    var typed=[];
    for(var c=0;c<17;c++){
      var v=row[c];
      if(r===0&&v!==headers[c])throw Error('ARCHIVE_HEADER_MISMATCH');
      if(typeof v==='string')typed.push(['string',v]);
      else if(typeof v==='number'&&Number.isFinite(v))typed.push(['number',Object.is(v,-0)?'-0':String(v)]);
      else if(typeof v==='boolean')typed.push(['boolean',v]);
      else if(v instanceof Date&&Number.isFinite(v.getTime()))typed.push(['date',v.toISOString()]);
      else throw Error('ARCHIVE_CELL_TYPE_INVALID');
    }
    rows.push(typed);
  }
  return JSON.stringify(['coldwatch-archive-cells-v1',17,rows]);
}
function dashboardArchiveDigest_(canonical){
  return Utilities.computeDigest(Utilities.DigestAlgorithm.SHA_256,canonical,Utilities.Charset.UTF_8).map(function(x){return ('0'+(x&255).toString(16)).slice(-2);}).join('');
}
