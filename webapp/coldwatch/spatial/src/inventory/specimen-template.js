// Future-only specimen-entry prototype. In-memory demo data, no IO/storage/network.
export const SLOT_IDS=Object.freeze(Array.from({length:9},(_,row)=>Array.from({length:9},(_,col)=>String.fromCharCode(65+row)+(col+1))).flat());
export const TEMPLATE_COLUMNS=Object.freeze(['slot','label','type','notes']);
const SLOT_SET=new Set(SLOT_IDS), MAX_INPUT=65536, LIMITS=Object.freeze({label:64,type:64,notes:240});
function fail(code,detail=''){const error=new Error(detail?code+': '+detail:code);error.code=code;throw error;}
function slotId(slot){if(typeof slot!=='string'||!SLOT_SET.has(slot))fail('INVALID_SLOT',String(slot));return slot;}
function field(value,key){
  if(value===undefined||value===null)return '';
  if(typeof value!=='string')fail('INVALID_FIELD',key);
  // Display-only plaintext; reject control characters and prevent spreadsheet-formula-leading fields.
  const result=value.trim();
  if(result.length>LIMITS[key]||/[\x00-\x1F\x7F]/.test(result)||/^[=+@-]/.test(result))fail('INVALID_FIELD',key);
  return result;
}
function recordFrom(slot,values){
  slotId(slot);
  if(!values||typeof values!=='object'||Array.isArray(values))fail('INVALID_RECORD');
  const result={slot,label:field(values.label,'label'),type:field(values.type,'type'),notes:field(values.notes,'notes')};
  if(!result.label)fail('LABEL_REQUIRED',slot);
  return Object.freeze(result);
}
// RFC4180-style quoted CSV or TSV. Reject stray/unterminated quotes; preserve escaped quotes.
function parseDelimited(text,delimiter){
  const rows=[];let row=[],part='',state='start',line=1,rowLine=1;
  function endCell(){row.push(part);part='';state='start';}
  function endRow(){endCell();if(row.some(v=>v.trim()!==''))rows.push({cells:row,line:rowLine});row=[];rowLine=line+1;}
  for(let i=0;i<text.length;i++){
    const c=text[i], newline=c==='\n'||c==='\r';
    if(state==='quoted'){
      if(c==='"'){if(text[i+1]==='"'){part+='"';i++;}else state='closed';}
      else if(newline){part+='\n';if(c==='\r'&&text[i+1]==='\n')i++;line++;}
      else part+=c;
      continue;
    }
    if(c===delimiter){endCell();continue;}
    if(newline){endRow();if(c==='\r'&&text[i+1]==='\n')i++;line++;continue;}
    if(state==='closed')fail('MALFORMED_QUOTE','line '+line);
    if(c==='"'){if(state!=='start')fail('MALFORMED_QUOTE','line '+line);state='quoted';}
    else{part+=c;state='plain';}
  }
  if(state==='quoted')fail('UNTERMINATED_QUOTE','line '+line);
  if(row.length||part!==''||state!=='start')endRow();
  return rows;
}
function parseTemplate(text){
  if(typeof text!=='string'||text.length>MAX_INPUT)fail('INVALID_INPUT','maximum 65536 characters');
  text=text.replace(/^\uFEFF/,'');
  const first=text.split(/\r\n|\n|\r/).find(line=>line.trim()!=='')||'';
  // Header supplies the only reliable delimiter; no silent guessing from notes.
  const delimiter=first.includes('\t')?'\t':',';
  const rows=parseDelimited(text,delimiter);
  if(!rows.length||rows[0].cells.length!==TEMPLATE_COLUMNS.length||
     rows[0].cells.some((c,i)=>c.trim().toLowerCase()!==TEMPLATE_COLUMNS[i]))fail('INVALID_HEADER','slot,label,type,notes');
  const seen=new Set(),records=[],errors=[];
  for(const {cells,line} of rows.slice(1)){
    if(cells.length!==4){errors.push({line,code:'COLUMN_COUNT'});continue;}
    const [slot,label,type,notes]=cells.map(v=>v.trim());
    if(!SLOT_SET.has(slot)){errors.push({line,slot,code:'INVALID_SLOT'});continue;}
    if(seen.has(slot)){errors.push({line,slot,code:'DUPLICATE_SLOT'});continue;}
    seen.add(slot);
    if(!label&&!type&&!notes)continue; // Empty cells in a blank template are no-op, never a deletion.
    try{records.push(recordFrom(slot,{label,type,notes}));}
    catch(error){errors.push({line,slot,code:error.code||'INVALID_RECORD'});}
  }
  return {records,errors};
}
export function exportBlankTemplate(format='csv'){
  if(format!=='csv'&&format!=='tsv')fail('INVALID_FORMAT');
  const separator=format==='csv'?',':'\t';
  return [TEMPLATE_COLUMNS.join(separator),...SLOT_IDS.map(slot=>[slot,'','',''].join(separator))].join('\r\n')+'\r\n';
}
export function createSpecimenInventory(){
  let records=new Map(), revision=0;
  const issued=new WeakMap();
  const getSlot=slot=>records.get(slotId(slot))||null;
  const listSlots=()=>Object.freeze(SLOT_IDS.map(slot=>Object.freeze({slot,record:getSlot(slot)})));
  function putSlot(slot,values,{overwrite=false}={}){
    const record=recordFrom(slot,values);
    if(records.has(slot)&&overwrite!==true)fail('OVERWRITE_REQUIRED',slot);
    records.set(slot,record);revision++;
    return record;
  }
  function clearSlot(slot){slotId(slot);if(!records.has(slot))return false;records.delete(slot);revision++;return true;}
  function preview(text){
    let parsed;
    try{parsed=parseTemplate(text);}
    catch(error){parsed={records:[],errors:[{code:error.code||'INVALID_INPUT',detail:error.message}]};}
    const entries=parsed.records.map(record=>Object.freeze({record,operation:records.has(record.slot)?'overwrite':'insert',existing:getSlot(record.slot)}));
    const errors=Object.freeze(parsed.errors.map(error=>Object.freeze(error)));
    const result=Object.freeze({
      valid:!errors.length,revision,entries:Object.freeze(entries),errors,
      inserts:entries.filter(e=>e.operation==='insert').length,
      overwrites:entries.filter(e=>e.operation==='overwrite').length,
      empty:entries.length===0,
    });
    issued.set(result,{revision,records:parsed.records,valid:result.valid});
    return result;
  }
  function applyBatch(previewResult,{overwrite=false}={}){
    const metadata=previewResult&&issued.get(previewResult);
    if(!metadata)fail('UNKNOWN_PREVIEW');
    if(metadata.revision!==revision)fail('STALE_PREVIEW');
    if(!metadata.valid)fail('INVALID_PREVIEW');
    if(overwrite!==true&&metadata.records.some(item=>records.has(item.slot)))fail('OVERWRITE_REQUIRED');
    // Commit only after all checks; build a new state, leaving no partial writes.
    const next=new Map(records);
    for(const record of metadata.records)next.set(record.slot,record);
    records=next;if(metadata.records.length)revision++;
    issued.delete(previewResult);
    return Object.freeze({applied:metadata.records.length,revision});
  }
  return Object.freeze({getSlot,listSlots,putSlot,clearSlot,preview,applyBatch,getRevision:()=>revision});
}
