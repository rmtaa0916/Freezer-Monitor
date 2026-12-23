import test from 'node:test';
import assert from 'node:assert/strict';
import { SLOT_IDS,TEMPLATE_COLUMNS,createSpecimenInventory,exportBlankTemplate } from '../src/inventory/specimen-template.js';

const header='slot,label,type,notes\n';
const errCode=code=>error=>error?.code===code;
test('81 unique slots and empty per-box inventory',()=>{
  assert.equal(SLOT_IDS.length,81);assert.equal(new Set(SLOT_IDS).size,81);
  assert.equal(SLOT_IDS[0],'A1');assert.equal(SLOT_IDS[80],'I9');
  const a=createSpecimenInventory(),b=createSpecimenInventory();
  a.putSlot('A1',{label:'DEMO-001'});assert.equal(b.getSlot('A1'),null);
  assert.equal(a.listSlots().length,81);assert.equal(a.listSlots()[0].record.label,'DEMO-001');
});
test('blank CSV and TSV templates have exact schema and 81 no-op slot rows',()=>{
  assert.deepEqual(TEMPLATE_COLUMNS,['slot','label','type','notes']);
  for(const format of ['csv','tsv']){
    const text=exportBlankTemplate(format);
    assert.equal(text.trimEnd().split(/\r\n/).length,82);
    const box=createSpecimenInventory(),p=box.preview(text);
    assert.equal(p.valid,true);assert.equal(p.empty,true);
    assert.equal(box.applyBatch(p).applied,0);assert.equal(box.getRevision(),0);
  }
  assert.throws(()=>exportBlankTemplate('html'),errCode('INVALID_FORMAT'));
});
test('put, explicitly edit, and clear one slot without touching neighboring slots',()=>{
  const box=createSpecimenInventory();
  box.putSlot('A1',{label:' DEMO-001 ',type:'Control'});box.putSlot('A2',{label:'DEMO-002'});
  assert.equal(box.getSlot('A1').label,'DEMO-001');
  assert.throws(()=>box.putSlot('A1',{label:'DEMO-EDIT'}),errCode('OVERWRITE_REQUIRED'));
  box.putSlot('A1',{label:'DEMO-EDIT'},{overwrite:true});assert.equal(box.getSlot('A1').label,'DEMO-EDIT');
  assert.equal(box.clearSlot('A1'),true);assert.equal(box.clearSlot('A1'),false);
  assert.equal(box.getSlot('A1'),null);assert.equal(box.getSlot('A2').label,'DEMO-002');
});
test('strict A1-I9 slot validation for individual and batch calls',()=>{
  const box=createSpecimenInventory();
  for(const slot of ['A0','I10','J1','AA1','a1','A01',' A1','',null]){
    assert.throws(()=>box.getSlot(slot),errCode('INVALID_SLOT'));
    assert.throws(()=>box.putSlot(slot,{label:'DEMO'}),errCode('INVALID_SLOT'));
    assert.throws(()=>box.clearSlot(slot),errCode('INVALID_SLOT'));
  }
  assert.equal(box.preview(header+'J1,DEMO,,').errors[0].code,'INVALID_SLOT');
  assert.equal(box.preview(header+'a1,DEMO,,').errors[0].code,'INVALID_SLOT');
});
test('CSV quoted fields and escaped double quote parse without splitting label',()=>{
  const box=createSpecimenInventory();
  const p=box.preview('\uFEFFslot,label,type,notes\r\nA1,"DEMO, 001",Control,"note ""quoted"""\r\nI9,DEMO-002,,');
  assert.equal(p.valid,true);assert.equal(p.inserts,2);
  assert.equal(p.entries[0].record.label,'DEMO, 001');
  assert.equal(p.entries[0].record.notes,'note "quoted"');
  assert.equal(box.getSlot('A1'),null);
  assert.equal(box.applyBatch(p).applied,2);assert.equal(box.getSlot('I9').label,'DEMO-002');
});
test('TSV honors commas in cells and previews without mutation',()=>{
  const box=createSpecimenInventory();
  const p=box.preview('slot\tlabel\ttype\tnotes\nB2\tDEMO,002\tControl\tExample note');
  assert.equal(p.valid,true);assert.equal(p.entries[0].record.label,'DEMO,002');
  assert.equal(box.getRevision(),0);assert.equal(box.getSlot('B2'),null);
});
test('malformed and unterminated quotes reject preview',()=>{
  const box=createSpecimenInventory();
  assert.equal(box.preview(header+'A1,"DEMO,,').errors[0].code,'UNTERMINATED_QUOTE');
  assert.equal(box.preview(header+'A1,DE"MO,,').errors[0].code,'MALFORMED_QUOTE');
  assert.equal(box.preview(header+'A1,"DEMO"x,,').errors[0].code,'MALFORMED_QUOTE');
});
test('bad headers, column counts, and missing labels cannot apply',()=>{
  const box=createSpecimenInventory();
  assert.equal(box.preview('A1,DEMO,,').errors[0].code,'INVALID_HEADER');
  const p=box.preview(header+'A1,DEMO,,\nB2,too,few\nC3,,Control,');
  assert.deepEqual(p.errors.map(x=>x.code),['COLUMN_COUNT','LABEL_REQUIRED']);
  assert.throws(()=>box.applyBatch(p),errCode('INVALID_PREVIEW'));
  assert.equal(box.getSlot('A1'),null);
});
test('duplicates across identical, occupied, and blank rows are not silently won by later row',()=>{
  const box=createSpecimenInventory();box.putSlot('A1',{label:'DEMO-OLD'});
  const p=box.preview(header+'A1,DEMO-NEW,,\nA1,DEMO-NEW,,\nB2,,,\nB2,DEMO-002,,');
  assert.deepEqual(p.errors.map(x=>x.code),['DUPLICATE_SLOT','DUPLICATE_SLOT']);
  assert.throws(()=>box.applyBatch(p,{overwrite:true}),errCode('INVALID_PREVIEW'));
  assert.equal(box.getSlot('A1').label,'DEMO-OLD');assert.equal(box.getSlot('B2'),null);
});
test('occupied slot preview discloses conflicts and apply requires explicit boolean overwrite',()=>{
  const box=createSpecimenInventory();box.putSlot('A1',{label:'DEMO-OLD'});
  const p=box.preview(header+'A1,DEMO-NEW,,\nI9,DEMO-002,,');
  assert.equal(p.overwrites,1);assert.equal(p.inserts,1);
  assert.equal(p.entries[0].existing.label,'DEMO-OLD');
  assert.throws(()=>box.applyBatch(p),errCode('OVERWRITE_REQUIRED'));
  assert.throws(()=>box.applyBatch(p,{overwrite:'true'}),errCode('OVERWRITE_REQUIRED'));
  assert.equal(box.getSlot('I9'),null);assert.equal(box.getSlot('A1').label,'DEMO-OLD');
  assert.equal(box.applyBatch(p,{overwrite:true}).applied,2);
  assert.equal(box.getSlot('A1').label,'DEMO-NEW');assert.equal(box.getSlot('I9').label,'DEMO-002');
});
test('blank rows cannot delete existing values, even with overwrite enabled',()=>{
  const box=createSpecimenInventory();box.putSlot('A1',{label:'DEMO-OLD'});
  const p=box.preview(exportBlankTemplate('csv'));
  assert.equal(p.empty,true);box.applyBatch(p,{overwrite:true});
  assert.equal(box.getSlot('A1').label,'DEMO-OLD');
});
test('preview invalidated by any actual edit and can neither be forged nor reused',()=>{
  const box=createSpecimenInventory(),other=createSpecimenInventory();
  let p=box.preview(header+'C3,DEMO,,');
  assert.throws(()=>other.applyBatch(p),errCode('UNKNOWN_PREVIEW'));
  assert.throws(()=>box.applyBatch({...p}),errCode('UNKNOWN_PREVIEW'));
  box.putSlot('A1',{label:'DEMO-001'});
  assert.throws(()=>box.applyBatch(p),errCode('STALE_PREVIEW'));assert.equal(box.getSlot('C3'),null);
  p=box.preview(header+'C3,DEMO,,');box.applyBatch(p);
  assert.throws(()=>box.applyBatch(p),errCode('UNKNOWN_PREVIEW'));
});
test('preview and records immutable; returned values cannot change stored state',()=>{
  const box=createSpecimenInventory(),p=box.preview(header+'A1,DEMO,,');
  assert.equal(Object.isFrozen(p),true);assert.equal(Object.isFrozen(p.entries),true);
  assert.equal(Object.isFrozen(p.entries[0].record),true);
  assert.throws(()=>{p.entries[0].record.label='CHANGED';},TypeError);
  box.applyBatch(p);
  assert.equal(box.getSlot('A1').label,'DEMO');
});
test('reject over-limit, control and formula-leading inputs; no partial changes',()=>{
  const box=createSpecimenInventory();
  for(const label of ['=1+1','+SUM','@DATA','-FORMULA','DEMO\u0000','x'.repeat(65)]){
    assert.throws(()=>box.putSlot('A1',{label}),errCode('INVALID_FIELD'));
  }
  const p=box.preview(header+'A1,DEMO,,\nB2,=FORMULA,,');
  assert.equal(p.errors[0].code,'INVALID_FIELD');
  assert.throws(()=>box.applyBatch(p,{overwrite:true}),errCode('INVALID_PREVIEW'));
  assert.equal(box.getSlot('A1'),null);
  assert.equal(box.preview('x'.repeat(65537)).errors[0].code,'INVALID_INPUT');
});
test('same exact preview on another box is unknown; each store independent',()=>{
  const first=createSpecimenInventory(),second=createSpecimenInventory();
  const p=first.preview(header+'I9,DEMO,,');
  assert.throws(()=>second.applyBatch(p),errCode('UNKNOWN_PREVIEW'));
  first.applyBatch(p);assert.equal(second.getSlot('I9'),null);
});
