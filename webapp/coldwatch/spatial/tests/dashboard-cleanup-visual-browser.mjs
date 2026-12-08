import {chromium} from 'playwright-core';
import {readFile,mkdir,writeFile} from 'node:fs/promises';
import {existsSync} from 'node:fs';
import {resolve,join,dirname} from 'node:path';
import {fileURLToPath} from 'node:url';
import {createHash} from 'node:crypto';
import assert from 'node:assert/strict';
const root=resolve(dirname(fileURLToPath(import.meta.url)),'..');
const evidence=resolve(root,'evidence/dashboard-cleanup-visual-j01');
const html=await readFile(resolve(root,'../Index.html'),'utf8');
const sha=x=>createHash('sha256').update(x).digest('hex');
const exe=[process.env.CHROMIUM_PATH,'/usr/bin/chromium','/usr/bin/chromium-browser'].find(p=>p&&existsSync(p));
const mock='<script>(function(){const t=Date.now();const mk=(minutes,value,visibility,events=[],reason="NO_ERROR")=>({time:t-minutes*60000,value,visibility,capture:visibility==="AVAILABLE_ADVISORY"?"INTEGRATED_CHECK_COMPLETE":"FRAME_DECODE_FAILED",events,reason,fingerprint:visibility==="AVAILABLE_ADVISORY"?"aaaaaaaaaaaaaaaa":null,age:2});const rows=[mk(25,83,"AVAILABLE_ADVISORY"),mk(20,null,"TEMPORARILY_UNAVAILABLE",["WOULD_ALERT_MONITORING_LOSS"],"SYNTHETIC_UNAVAILABLE"),mk(15,71,"RECOVERING",[],"SYNTHETIC_RECOVERY_PENDING"),mk(10,79,"AVAILABLE_ADVISORY",["WOULD_ALERT_AT_OR_BELOW_THRESHOLD"]),mk(5,null,"TEMPORARILY_UNAVAILABLE"),mk(0,82,"AVAILABLE_ADVISORY",["WOULD_REPORT_MONITORING_RESTORED"])];window.__cwRows=rows;window.__cwMode="mixed";window.google={script:{run:(function runner(ok,fail){return {withSuccessHandler:f=>runner(f,fail),withFailureHandler:f=>runner(ok,f),getFreezerDashboard(){queueMicrotask(()=>ok({version:1,generatedAt:t,threshold:79,intervalMinutes:5,source:"synthetic",rows:window.__cwMode==="empty"?rows.filter(r=>r.visibility!=="AVAILABLE_ADVISORY"):window.__cwMode==="single"?[rows[0],rows[1]]:rows}))}}})()}};Object.defineProperty(window,"WebGL2RenderingContext",{value:undefined,configurable:true});})();</script>';

await mkdir(evidence,{recursive:true});
const report={synthetic:true,candidateSha256:sha(html),checks:0,cases:[],screenshots:[]};
const browser=await chromium.launch({executablePath:exe,headless:true,timeout:15000,args:['--no-sandbox','--disable-dev-shm-usage','--disable-gpu','--disable-background-networking']});
try {
 for(const width of [390,1024])for(const theme of ['light','dark']){
  const ctx=await browser.newContext({viewport:{width,height:900},colorScheme:theme,reducedMotion:'reduce',serviceWorkers:'block'});
  const p=await ctx.newPage(),errors=[],requests=[];
  p.on('pageerror',e=>errors.push(e.message));
  await ctx.route('**/*',r=>{const u=r.request().url();if(u.startsWith('data:')||u==='about:blank')return r.continue();requests.push(u);return r.abort()});
  await p.setContent(html.replace('<head>','<head>'+mock),{waitUntil:'domcontentloaded',timeout:15000});
  await p.waitForFunction(()=>document.querySelector('#cw-triage .cw-triage-digits')?.textContent==='82',null,{timeout:8000});
  if(await p.locator('html').getAttribute('data-theme')!==theme)await p.locator('#theme').click();
  const facts=await p.evaluate(()=>{
   const buttons=[...document.querySelectorAll('#events .event>.cw-triage-small')];
   const rect=e=>e.getBoundingClientRect();
   const list=document.querySelector('#events'),camera=document.querySelector('#cameraViewport'),controls=document.querySelector('.camera-controls');
   return {buttons:buttons.map(b=>{const r=rect(b),row=rect(b.closest('.event')),l=rect(list);return {width:r.width,height:r.height,contained:r.left>=row.left&&r.right<=row.right+1&&r.top>=l.top&&r.bottom<=l.bottom+1}}),cameraGap:rect(controls).top-rect(camera).bottom,overflow:document.documentElement.scrollWidth>innerWidth+1,history:document.querySelectorAll('#rows tr').length};
  });
  assert.equal(facts.buttons.length,3);assert(facts.buttons.every(b=>b.width>=76&&b.height>=44&&b.contained),JSON.stringify(facts));report.checks++;
  assert(Math.abs(facts.cameraGap)<=2,JSON.stringify(facts));assert(!facts.overflow);report.checks++;
  assert.equal(facts.history,6);assert.equal(await p.locator('#value').innerText(),'82');report.checks++;
  const file='fixed-'+theme+'-'+width+'.png';await p.screenshot({path:join(evidence,file),fullPage:true,animations:'disabled',timeout:10000});const bytes=await readFile(join(evidence,file));report.screenshots.push({file,bytes:bytes.length,sha256:sha(bytes)});
  await p.locator('#events .event>.cw-triage-small').first().click();assert.match(await p.locator('#cw-evidence-details').innerText(),/WOULD_REPORT_MONITORING_RESTORED/);assert(await p.locator('#cw-evidence-image').isHidden());await p.locator('#cw-evidence-close').click();report.checks++;
  assert.equal(errors.length,0,errors.join('|'));assert.equal(requests.length,0,requests.join('|'));report.checks++;
  report.cases.push({width,theme,...facts});await ctx.close();
 }
}finally{await browser.close()}
await writeFile(join(evidence,'visual-checks.json'),JSON.stringify(report,null,2)+'\n');
console.log('VISUAL_FIX_PASS checks='+report.checks+' screenshots='+report.screenshots.length);
