// Read-only, authenticated diagnostic status. No camera or network call.
function freezerSourceQualityStatusH05() {
  var lock=LockService.getScriptLock();
  if(!lock.tryLock(1000))return {state:'BUSY'};
  try {
    var raw=PropertiesService.getScriptProperties().getProperty('FREEZER_SOURCE_CANARY_H05_JOURNAL');
    if(raw===null)return {state:'EMPTY'};
    var j;try{j=JSON.parse(raw);}catch(e){return {state:'INVALID'};}
    if(!freezerSourceJournalValidH05_(j))return {state:'INVALID'};
    return {state:'PRESENT',samples:j.samples.map(function(s){
      var out={attribute:s.attribute,state:s.state};
      if(s.state==='COMPLETE')out.dimensions={width:s.dimensions.width,height:s.dimensions.height};
      return out;
    })};
  }finally{lock.releaseLock();}
}
