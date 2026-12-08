import {chromium} from 'playwright-core';
import {readFile,mkdir,writeFile} from 'node:fs/promises';
import {existsSync} from 'node:fs';
import {resolve,join,dirname} from 'node:path';
import {fileURLToPath} from 'node:url';
import {createHash} from 'node:crypto';
import assert from 'node:assert/strict';
import {AMBIENT_STYLE,EQUIPMENT_ART} from '../scripts/ambient-shell.mjs';
const root=resolve(dirname(fileURLToPath(import.meta.url)),'..');
const evidence=process.env.CW_EVIDENCE_DIR||resolve(root,'evidence/ambient-acceptance');
const after=await readFile(resolve(root,'../Index.html'),'utf8');
const before=after.replace(AMBIENT_STYLE,'').replace(EQUIPMENT_ART,'');
const sha=s=>createHash('sha256').update(s).digest('hex');
if(before===after)throw Error('Ambient layer absent');
if(process.env.CW_BASELINE_HTML)assert.equal(before,await readFile(process.env.CW_BASELINE_HTML,'utf8'));
const exe=[process.env.CHROMIUM_PATH,'/usr/bin/chromium','/usr/bin/chromium-browser'].find(p=>p&&existsSync(p));
if(!exe)throw Error('Chromium unavailable');
const mock='<script>(function(){const t=Date.now();const row={time:t,value:82,visibility:"AVAILABLE_ADVISORY",capture:"INTEGRATED_CHECK_COMPLETE",events:["WOULD_REPORT_MONITORING_RESTORED"],reason:"SYNTHETIC_RECOVERY",fingerprint:"aaaaaaaaaaaaaaaa",age:2};window.google={script:{run:(function runner(ok,fail){return {withSuccessHandler:f=>runner(f,fail),withFailureHandler:f=>runner(ok,f),getFreezerDashboard(){queueMicrotask(()=>ok({version:1,generatedAt:t,threshold:79,intervalMinutes:5,source:"synthetic",rows:[row]}))}}})()}};Object.defineProperty(window,"WebGL2RenderingContext",{value:undefined,configurable:true});})();</script>';
await mkdir(evidence,{recursive:true});
const report={synthetic:true,beforeSha256:sha(before),afterSha256:sha(after),checks:0,screenshots:[],cases:[]};
const b=await chromium.launch({executablePath:exe,headless:true,timeout:15000,args:['--no-sandbox','--disable-dev-shm-usage','--disable-gpu','--disable-background-networking']});
try{
 for(const width of [390,1024])for(const theme of ['light','dark'])for(const [name,html] of [['before',before],['after',after]]){
  const ctx=await b.newContext({viewport:{width,height:900},colorScheme:theme,reducedMotion:'reduce',serviceWorkers:'block'});
  const p=await ctx.newPage();const errors=[],requests=[];p.on('pageerror',e=>errors.push(e.message));
  await ctx.route('**/*',route=>{const url=route.request().url();if(url.startsWith('data:')||url==='about:blank')return route.continue();requests.push(url);return route.abort()});
  await p.setContent(html.replace('<head>','<head>'+mock),{waitUntil:'domcontentloaded',timeout:15000});
  await p.waitForFunction(()=>document.querySelector('#cw-triage .cw-triage-digits')?.textContent==='82',null,{timeout:8000});
  if(await p.locator('html').getAttribute('data-theme')!==theme)await p.locator('#theme').click();
  assert.equal(await p.locator('html').getAttribute('data-theme'),theme);
  const state=()=>p.evaluate(()=>({background:getComputedStyle(document.body).backgroundImage,art:!!document.querySelector('.cw-ambient-equipment')?.getClientRects().length,overflow:document.documentElement.scrollWidth>innerWidth+1,engine:!!window.__COLDWATCH_SPATIAL__,reading:document.querySelector('#value')?.textContent,triage:document.querySelector('#cw-triage .cw-triage-digits')?.textContent}));
  const s=await state();assert.equal(s.overflow,false);assert.equal(s.engine,false);assert.equal(s.reading,'82');assert.equal(s.triage,'82');assert.equal(s.art,name==='after');assert.equal(s.background.includes('radial-gradient'),name==='after');report.checks++;
  const filename=name+'-'+theme+'-'+width+'.png';
  await p.screenshot({path:join(evidence,filename),timeout:8000,animations:'disabled',fullPage:true});
  const bytes=await readFile(join(evidence,filename));report.screenshots.push({name:filename,bytes:bytes.length,sha256:sha(bytes)});
  await p.locator('#cw-launch-spatial').click();
  await p.waitForFunction(()=>document.body.classList.contains('cw-2d-mode'),null,{timeout:8000});
  const fallback=await state();assert.equal(fallback.reading,'82');assert.equal(fallback.triage,'82');assert.equal(fallback.engine,false);assert.equal(fallback.overflow,false);assert.equal(fallback.background.includes('radial-gradient'),name==='after');assert.equal(fallback.art,name==='after');assert.equal(errors.length,0,errors.join('|'));assert.equal(requests.length,0,requests.join('|'));report.checks++;
  report.cases.push({name,theme,width,initial:s,fallback});await ctx.close();
 }
}finally{await b.close()}
await writeFile(join(evidence,'ambient-browser.json'),JSON.stringify(report,null,2)+'\n');
console.log('AMBIENT_BROWSER_PASS checks='+report.checks+' screenshots='+report.screenshots.length+' synthetic_only=true');
