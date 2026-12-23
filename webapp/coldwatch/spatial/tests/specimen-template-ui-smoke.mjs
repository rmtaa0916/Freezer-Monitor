import {chromium} from 'playwright-core';
import {readFile} from 'node:fs/promises';
import assert from 'node:assert/strict';
const src=(await readFile('src/inventory/specimen-template.js','utf8')).replaceAll('export const ','const ').replaceAll('export function ','function ');
const ui=(await readFile('src/inventory/specimen-template-ui.js','utf8')).replace(/^import .*?;\n/,'').replace('export function ','function ');
const browser=await chromium.launch({executablePath:'/usr/bin/chromium',headless:true,args:['--no-sandbox','--disable-gpu','--disable-dev-shm-usage']});
try{
 const page=await browser.newPage();const errors=[];page.on('pageerror',e=>errors.push(e.message));
 await page.setContent('<div id="demo"></div><script>'+src+'\n'+ui+'\nwindow.demo=mountSpecimenTemplate(document.querySelector("#demo"));window.demo.setBox("NP-01");</script>');
 assert.equal(await page.locator('.cw-vial-grid button').count(),81);
 await page.locator('.cw-vial-grid button').filter({hasText:/^A1$/}).click();
 console.log('FIELD',await page.locator('input').count(),await page.locator('input').evaluateAll(xs=>xs.map(x=>({type:x.type,placeholder:x.placeholder,visible:!!x.getClientRects().length}))),errors);await page.locator('input[placeholder="DEMO-001"]').fill('DEMO-001',{timeout:3000});await page.locator('fieldset select').selectOption('Normal plasma');await page.getByRole('button',{name:'Put specimen'}).click();
 assert.equal(await page.locator('.cw-vial-grid button[data-occupied=true]').count(),1);
 await page.locator('summary').click();await page.locator('textarea').fill('slot,label,type,notes\nA1,DEMO-002,Normal plasma,edit\nB2,DEMO-003,Normal plasma,new');await page.getByRole('button',{name:'Preview batch'}).click();
 assert.equal(await page.getByRole('button',{name:'Apply preview'}).isDisabled(),true);
 await page.getByLabel('Allow replacing occupied slots').check();await page.getByRole('button',{name:'Apply preview'}).click();
 assert.equal(await page.locator('.cw-vial-grid button[data-occupied=true]').count(),2);
 await page.evaluate(()=>window.demo.setBox('NP-02'));assert.equal(await page.locator('.cw-vial-grid button[data-occupied=true]').count(),0);
 await page.evaluate(()=>window.demo.setBox('NP-01'));assert.equal(await page.locator('.cw-vial-grid button[data-occupied=true]').count(),2);
 assert.deepEqual(errors,[]);
 console.log('TEMPLATE_UI_PASS 81 slots, single put, guarded batch overwrite, per-box isolation');
}finally{await browser.close()}
