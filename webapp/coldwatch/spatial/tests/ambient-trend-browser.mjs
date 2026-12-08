import {chromium} from 'playwright-core';
import {readFile,mkdir,writeFile} from 'node:fs/promises';
import {existsSync} from 'node:fs';
import {resolve,join,dirname} from 'node:path';
import {fileURLToPath} from 'node:url';
import {createHash} from 'node:crypto';
import assert from 'node:assert/strict';
const root=resolve(dirname(fileURLToPath(import.meta.url)),'..');
const evidence=process.env.CW_EVIDENCE_DIR||resolve(root,'evidence/ambient-trend-acceptance');
const candidate=await readFile(resolve(root,'../Index.html'),'utf8');
const baseline=await readFile(process.env.CW_BASELINE_HTML,'utf8');
const sha=x=>createHash('sha256').update(x).digest('hex');
const exe=[process.env.CHROMIUM_PATH,'/usr/bin/chromium','/usr/bin/chromium-browser'].find(p=>p&&existsSync(p));
const mock='<script>(function(){const t=Date.now();const mk=(minutes,value,visibility,events=[],reason="NO_ERROR")=>({time:t-minutes*60000,value,visibility,capture:visibility==="AVAILABLE_ADVISORY"?"INTEGRATED_CHECK_COMPLETE":"FRAME_DECODE_FAILED",events,reason,fingerprint:visibility==="AVAILABLE_ADVISORY"?"aaaaaaaaaaaaaaaa":null,age:2});const rows=[mk(25,83,"AVAILABLE_ADVISORY"),mk(20,null,"TEMPORARILY_UNAVAILABLE",["WOULD_ALERT_MONITORING_LOSS"],"SYNTHETIC_UNAVAILABLE"),mk(15,71,"RECOVERING",[],"SYNTHETIC_RECOVERY_PENDING"),mk(10,79,"AVAILABLE_ADVISORY",["WOULD_ALERT_AT_OR_BELOW_THRESHOLD"]),mk(5,null,"TEMPORARILY_UNAVAILABLE"),mk(0,82,"AVAILABLE_ADVISORY",["WOULD_REPORT_MONITORING_RESTORED"])];window.__cwRows=rows;window.__cwMode="mixed";window.google={script:{run:(function runner(ok,fail){return {withSuccessHandler:f=>runner(f,fail),withFailureHandler:f=>runner(ok,f),getFreezerDashboard(){queueMicrotask(()=>ok({version:1,generatedAt:t,threshold:79,intervalMinutes:5,source:"synthetic",rows:window.__cwMode==="empty"?rows.filter(r=>r.visibility!=="AVAILABLE_ADVISORY"):window.__cwMode==="single"?[rows[0],rows[1]]:rows}))}}})()}};Object.defineProperty(window,"WebGL2RenderingContext",{value:undefined,configurable:true});})();</script>';
await mkdir(evidence,{recursive:true});
const report={synthetic:true,baselineSha256:sha(baseline),candidateSha256:sha(candidate),checks:0,screenshots:[],cases:[]};
const browser=await chromium.launch({executablePath:exe,headless:true,timeout:15000,args:['--no-sandbox','--disable-dev-shm-usage','--disable-gpu','--disable-background-networking']});
try{
 for(const width of [390,1024])for(const theme of ['light','dark'])for(const [name,html] of [['before',baseline],['after',candidate]]){
  const ctx=await browser.newContext({viewport:{width,height:900},colorScheme:theme,reducedMotion:'reduce',serviceWorkers:'block'});
  const p=await ctx.newPage();const errors=[],requests=[];p.on('pageerror',e=>errors.push(e.message));
  await ctx.route('**/*',r=>{const u=r.request().url();if(u.startsWith('data:')||u==='about:blank')return r.continue();requests.push(u);return r.abort()});
  await p.setContent(html.replace('<head>','<head>'+mock),{waitUntil:'domcontentloaded',timeout:15000});
  await p.waitForFunction(()=>document.querySelector('#cw-triage .cw-triage-digits')?.textContent==='82',null,{timeout:8000});
  if(await p.locator('html').getAttribute('data-theme')!==theme)await p.locator('#theme').click();
  const path=p.locator('#chart path[stroke="var(--accent)"]');
  const d=await path.getAttribute('d');const moves=(d.match(/M/g)||[]).length;const links=(d.match(/L/g)||[]).length;
  const indices=await p.locator('#chart circle[data-row-index]').evaluateAll(nodes=>nodes.map(n=>Number(n.getAttribute('data-row-index'))));
  assert.deepEqual(indices,[0,3,5]);const connected=name==='after'||process.env.CW_BASELINE_CONNECTED==='1';assert.equal(moves,connected?1:3);assert.equal(links,connected?2:0);
  assert.equal(await p.locator('#rows tr').count(),6);assert.equal(await p.locator('#rows .small-status').filter({hasText:'Unavailable'}).count(),3);
  assert.match(await p.locator('#events').innerText(),/Monitoring interrupted/);
  assert.equal(await p.evaluate(()=>document.documentElement.scrollWidth>innerWidth+1),false);
  assert.equal(await p.evaluate(()=>!!window.__COLDWATCH_SPATIAL__),false);
  if(name==='after'){
   assert.equal(await p.locator('#hero .reading .cw-ambient-equipment').count(),1);assert.equal(await p.locator('#hero .reading .cw-ambient-equipment svg').getAttribute('viewBox'),'0 0 104 132');
   assert.match(await p.locator('.chart-note').innerText(),/no readings are estimated/);
   const xs=await p.locator('#chart circle[data-row-index]').evaluateAll(ns=>ns.map(n=>Number(n.getAttribute('cx'))));
   assert(Math.abs((xs[1]-xs[0])/(xs[2]-xs[1])-1.5)<.001);
   assert.equal(await p.locator('#chartReadout').innerText(),'3 readings');
  }
  report.checks++;
  const file=name+'-'+theme+'-'+width+'.png';await p.screenshot({path:join(evidence,file),fullPage:true,animations:'disabled',timeout:10000});
  const bytes=await readFile(join(evidence,file));report.screenshots.push({name:file,bytes:bytes.length,sha256:sha(bytes)});
  if(name==='after'){
   await p.locator('#chartNext').click();assert.match(await p.locator('#chartReadout').innerText(),/Reading 83/);
   await p.locator('#chartNext').click();assert.match(await p.locator('#chartReadout').innerText(),/Reading 79/);
   await p.locator('#chartNext').click();assert.match(await p.locator('#chartReadout').innerText(),/Reading 82/);
   await p.locator('#refresh').click();await p.waitForTimeout(100);assert.match(await p.locator('#chartReadout').innerText(),/Reading 82/);report.checks++;
   await p.locator('#filter').selectOption('unavailable');assert.equal(await p.locator('#rows tr').count(),3);
   await p.locator('#rows tr .cw-triage-small').first().click();assert.match(await p.locator('#cw-evidence-details').innerText(),/TEMPORARILY_UNAVAILABLE/);assert(await p.locator('#cw-evidence-image').isHidden());await p.locator('#cw-evidence-close').click();report.checks++;
   await p.evaluate(()=>window.__cwMode='empty');await p.locator('#refresh').click();await p.waitForTimeout(100);
   assert.equal(await path.getAttribute('d'),'');assert.equal(await p.locator('#chart circle[data-row-index]').count(),0);assert(await p.locator('#chartNext').isDisabled());assert.equal(await p.locator('#cw-triage .cw-triage-digits').innerText(),'—');report.checks++;
   await p.evaluate(()=>window.__cwMode='single');await p.locator('#refresh').click();await p.waitForTimeout(100);assert.equal(await p.locator('#chart circle[data-row-index]').count(),1);assert.equal(((await path.getAttribute('d')).match(/L/g)||[]).length,0);report.checks++;
   await p.locator('#cw-launch-spatial').click();await p.waitForFunction(()=>document.body.classList.contains('cw-2d-mode'),null,{timeout:8000});assert(await p.locator('#value').isVisible());assert(await p.locator('.cw-ambient-equipment').isVisible());report.checks++;
  }
  assert.equal(errors.length,0,errors.join('|'));assert.equal(requests.length,0,requests.join('|'));
  report.cases.push({name,width,theme,moves,links,indices});await ctx.close();
 }
}finally{await browser.close()}
await writeFile(join(evidence,'browser-evidence.json'),JSON.stringify(report,null,2)+'\n');
console.log('AMBIENT_TREND_PASS checks='+report.checks+' screenshots='+report.screenshots.length+' synthetic_only=true');
