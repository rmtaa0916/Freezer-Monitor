import {SLOT_IDS,createSpecimenInventory,exportBlankTemplate} from './specimen-template.js';
const TYPES=['Normal plasma','QFT-activated plasma','PAXgene','Serum','Sputum','Whole blood','Other sample'];
export function mountSpecimenTemplate(root,{onSelect=()=>{},onChange=()=>{}}={}){
 const stores=new Map();let activeBox=null,slot='A1',preview=null;
 const make=(tag,text='',attrs={})=>{const el=document.createElement(tag);el.textContent=text;for(const [k,v] of Object.entries(attrs)){if(k==='class')el.className=v;else el.setAttribute(k,v)}return el};
 const note=make('p','Prototype only: use demo IDs. Nothing is saved to the real specimen tracker.',{class:'cw-specimen-note'});
 const heading=make('h3','Vial grid · 81 positions');
 const grid=make('div','',{class:'cw-vial-grid','aria-label':'Select a vial slot'});
 const buttons=new Map();
 for(const id of SLOT_IDS){const b=make('button',id,{type:'button','aria-pressed':'false'});b.addEventListener('click',()=>select(id,true));grid.append(b);buttons.set(id,b)}
 const fieldset=make('fieldset','',{class:'cw-specimen-fields'}),legend=make('legend','Slot A1');fieldset.append(legend);
 const label=make('input','',{type:'text',maxlength:'64',placeholder:'DEMO-001'});
 const type=make('select');type.append(make('option','Select type',{value:''}));TYPES.forEach(v=>type.append(make('option',v,{value:v})));
 const notes=make('input','',{type:'text',maxlength:'240',placeholder:'Optional demo note'});
 function labeled(title,input){const l=make('label',title);l.append(input);return l}
 fieldset.append(labeled('Specimen label',label),labeled('Specimen type',type),labeled('Notes',notes));
 const save=make('button','Put specimen',{type:'button'}),clear=make('button','Clear slot',{type:'button'});
 const clearBox=make('input','',{type:'checkbox'}),clearConfirm=labeled('Confirm clearing this virtual slot',clearBox);
 fieldset.append(save,clearConfirm,clear);
 const batch=make('details','',{class:'cw-specimen-batch'}),summary=make('summary','Batch entry / paste template');
 const info=make('p','Paste CSV or tab-separated spreadsheet cells. Headers: slot, label, type, notes. Empty rows do not delete slots.');
 const paste=make('textarea','',{rows:'5',placeholder:'slot,label,type,notes\nA1,DEMO-001,Normal plasma,Example'});
 const blank=make('button','Load blank 81-slot TSV',{type:'button'}),check=make('button','Preview batch',{type:'button'});
 const overwrite=make('input','',{type:'checkbox'}),owLabel=labeled('Allow replacing occupied slots',overwrite);
 const apply=make('button','Apply preview',{type:'button'}),report=make('div','',{class:'cw-batch-report',role:'status'});
 batch.append(summary,info,paste,blank,check,owLabel,apply,report);
 const status=make('p','',{class:'cw-specimen-status',role:'status'});
 root.append(note,heading,grid,fieldset,batch,status);
 function store(){if(!activeBox)return null;if(!stores.has(activeBox))stores.set(activeBox,createSpecimenInventory());return stores.get(activeBox)}
 function announce(msg){status.textContent=msg;}
 function updateGrid(){const s=store();if(!s)return;for(const {slot:id,record} of s.listSlots()){const b=buttons.get(id);b.dataset.occupied=record?'true':'false';b.setAttribute('aria-pressed',String(id===slot));b.title=record?'Occupied demo slot '+id:'Empty slot '+id;}onChange(s.listSlots().filter(x=>x.record).map(x=>x.record))}
 function updateForm(){const s=store();if(!s)return;const r=s.getSlot(slot);legend.textContent='Slot '+slot;label.value=r?.label||'';if(r?.type&&!Array.from(type.options).some(o=>o.value===r.type))type.append(make('option',r.type,{value:r.type}));type.value=r?.type||'';notes.value=r?.notes||'';save.textContent=r?'Save edit':'Put specimen';clearConfirm.hidden=!r;clear.disabled=!r;clearBox.checked=false}
 function select(id,notify=false){if(!SLOT_IDS.includes(id)||!store())return;slot=id;updateGrid();updateForm();if(notify)onSelect(id);}
 function invalidatePreview(){preview=null;overwrite.checked=false;apply.disabled=true;report.replaceChildren();}
 function setBox(id){
  if(activeBox===id)return;
  activeBox=id||null;slot='A1';paste.value='';invalidatePreview();announce('');
  if(activeBox){updateGrid();updateForm()}
 }
 save.addEventListener('click',()=>{try{const s=store();if(!s)return;s.putSlot(slot,{label:label.value,type:type.value,notes:notes.value},{overwrite:!!s.getSlot(slot)});invalidatePreview();updateGrid();updateForm();announce('Virtual slot '+slot+' updated.')}catch(e){announce(e.code==='LABEL_REQUIRED'?'Enter a demo specimen label.':'Invalid field: '+(e.code||'INPUT_ERROR'))}});
 clear.addEventListener('click',()=>{if(!clearBox.checked){announce('Tick the confirmation to clear this virtual slot.');return}if(store()?.clearSlot(slot)){invalidatePreview();updateGrid();updateForm();announce('Virtual slot '+slot+' is now empty.')}});
 paste.addEventListener('input',invalidatePreview);
 blank.addEventListener('click',()=>{paste.value=exportBlankTemplate('tsv');invalidatePreview();paste.focus();paste.select();announce('Blank template selected. Copy it into a spreadsheet or paste filled rows here.')});
 function reconsider(){apply.disabled=!preview?.valid||preview.empty||(preview.overwrites>0&&!overwrite.checked)}
 overwrite.addEventListener('change',reconsider);
 check.addEventListener('click',()=>{if(!store())return;preview=store().preview(paste.value);report.replaceChildren();
  if(!preview.valid){report.append(make('p','Batch rejected: '+preview.errors.length+' issue(s).'));const list=make('ul');for(let e of preview.errors.slice(0,15))list.append(make('li',(e.line?'Line '+e.line+': ':'')+e.code));report.append(list)}
  else{report.append(make('p',preview.inserts+' new slots · '+preview.overwrites+' corrections'));const list=make('ul');for(let e of preview.entries.slice(0,12))list.append(make('li',e.record.slot+' — '+e.operation+' — '+e.record.label));if(preview.entries.length>12)list.append(make('li','… '+(preview.entries.length-12)+' more'));report.append(list)}
  reconsider();
 });
 apply.addEventListener('click',()=>{try{if(!preview)return;const r=store().applyBatch(preview,{overwrite:overwrite.checked});invalidatePreview();updateGrid();updateForm();announce(r.applied+' virtual slot(s) updated; no external data saved.');}catch(e){announce('Batch not applied: '+(e.code||'INPUT_ERROR'));invalidatePreview()}});
 invalidatePreview();
 return {setBox,select,selectedSlot:()=>slot,entries:()=>store()?.listSlots().filter(x=>x.record).map(x=>x.record)||[]};
}
