import {chromium} from 'playwright-core';
import {readFile,mkdir,writeFile} from 'node:fs/promises';
import {existsSync} from 'node:fs';
import {resolve,join,dirname} from 'node:path';
import {fileURLToPath} from 'node:url';
import {createHash} from 'node:crypto';
import assert from 'node:assert/strict';
const root=resolve(dirname(fileURLToPath(import.meta.url)),'..');
const evidence=resolve(root,'evidence/top-summary-l01');
const html=await readFile(resolve(root,'../Index.html'),'utf8');
const sha=x=>createHash('sha256').update(x).digest('hex');
const exe=[process.env.CHROMIUM_PATH,'/usr/bin/chromium','/usr/bin/chromium-browser'].find(p=>p&&existsSync(p));
const mock='<script>(function(){const t=Date.now();const mk=(minutes,value,visibility,events=[],reason="NO_ERROR")=>({time:t-minutes*60000,value,visibility,capture:visibility==="AVAILABLE_ADVISORY"?"INTEGRATED_CHECK_COMPLETE":"FRAME_DECODE_FAILED",events,reason,fingerprint:visibility==="AVAILABLE_ADVISORY"?"aaaaaaaaaaaaaaaa":null,age:2});const rows=[mk(25,83,"AVAILABLE_ADVISORY"),mk(20,null,"TEMPORARILY_UNAVAILABLE",["WOULD_ALERT_MONITORING_LOSS"],"SYNTHETIC_UNAVAILABLE"),mk(15,71,"RECOVERING",[],"SYNTHETIC_RECOVERY_PENDING"),mk(10,79,"AVAILABLE_ADVISORY",["WOULD_ALERT_AT_OR_BELOW_THRESHOLD"]),mk(5,null,"TEMPORARILY_UNAVAILABLE"),mk(0,82,"AVAILABLE_ADVISORY",["WOULD_REPORT_MONITORING_RESTORED"])];const cv=document.createElement("canvas");cv.width=640;cv.height=360;const cx=cv.getContext("2d");cx.fillStyle="#27394a";cx.fillRect(0,0,640,360);cx.fillStyle="#10232b";cx.fillRect(160,85,320,155);cx.fillStyle="#7de9bd";cx.font="bold 100px monospace";cx.textAlign="center";cx.fillText("82",320,194);cx.fillStyle="#fff";cx.font="20px sans-serif";cx.fillText("SYNTHETIC TEST IMAGE",320,305);window.__snapshotMode="latest";const snap=()=>window.__snapshotMode==="none"?null:{base64:cv.toDataURL("image/jpeg").split(",")[1],fingerprint:"aaaaaaaaaaaaaaaa",loggedAt:t,matched:true,latest:window.__snapshotMode==="latest",updatedAt:t,captureAt:t,clockOk:true};window.__cwRows=rows;window.__cwMode="mixed";window.google={script:{run:(function runner(ok,fail){return {withSuccessHandler:f=>runner(f,fail),withFailureHandler:f=>runner(ok,f),getFreezerDashboard(){queueMicrotask(()=>ok({version:1,generatedAt:t,threshold:79,intervalMinutes:5,source:"synthetic",snapshot:snap(),rows:window.__cwMode==="empty"?rows.filter(r=>r.visibility!=="AVAILABLE_ADVISORY"):window.__cwMode==="single"?[rows[0],rows[1]]:rows}))}}})()}};Object.defineProperty(window,"WebGL2RenderingContext",{value:undefined,configurable:true});})();</script>';
await mkdir(evidence,{recursive:true});
const report={checks:0,synthetic:true,candidateSha256:sha(html),screenshots:[],cases:[]};
const browser=await chromium.launch({executablePath:exe,headless:true,timeout:15000,args:['--no-sandbox','--disable-dev-shm-usage','--disable-gpu','--disable-background-networking']});
try{
for(const width of [390,1024])for(const theme of ['light','dark']){
const ctx=await browser.newContext({viewport:{width,height:900},colorScheme:theme,reducedMotion:'reduce',serviceWorkers:'block'});
const p=await ctx.newPage(),errors=[],requests=[];p.on('pageerror',e=>errors.push(e.message));await ctx.route('**/*',r=>{const u=r.request().url();if(u.startsWith('data:')||u==='about:blank')return r.continue();requests.push(u);return r.abort()});
await p.setContent(html.replace('<head>','<head>'+mock),{waitUntil:'domcontentloaded',timeout:15000});
await p.waitForFunction(()=>document.querySelector('#value')?.textContent==='−82°C'&&document.querySelector('#cameraImage')?.naturalWidth>0,null,{timeout:8000});
if(await p.locator('html').getAttribute('data-theme')!==theme)await p.locator('#theme').click();
const facts=await p.evaluate(()=>{const r=e=>document.querySelector(e).getBoundingClientRect();return {topBeforeCards:r('.cw-top-summary').bottom<=r('.observation-grid').top+1,advisoryFirst:r('#hero').top<=r('.camera-section').top+1,overflow:document.documentElement.scrollWidth>innerWidth+1,ids:['health','logAge','frameAge','sampleTime','cameraState','cameraTime'].map(id=>document.querySelectorAll('#'+id).length)}});
assert(facts.topBeforeCards);assert(facts.advisoryFirst);assert(!facts.overflow);assert(facts.ids.every(n=>n===1));report.checks++;
assert(await p.locator('#health').isVisible());assert(await p.locator('#logAge').isVisible());assert(await p.locator('#frameAge').isVisible());assert(await p.locator('#cw-triage .cw-triage-age').isHidden());report.checks++;
assert.equal(await p.locator('#cameraState').innerText(),'Latest image');assert.match(await p.locator('#cameraTime').innerText(),/^Captured /);assert(await p.locator('#cameraOverlay').isHidden());assert(await p.locator('#cameraImage').isVisible());report.checks++;
for(const mode of ['latest','none','previous']){
await p.evaluate(m=>window.__snapshotMode=m,mode);await p.locator('#refresh').click();await p.waitForFunction(m=>m==='none'?document.querySelector('#cameraImage').hidden:m==='latest'?document.querySelector('#cameraState').textContent==='Latest image':document.querySelector('#cameraState').textContent==='Previous image',mode,{timeout:5000});
if(mode==='none'){assert(await p.locator('#cameraState').isHidden());assert.equal(await p.locator('#cameraTime').innerText(),'');assert(await p.locator('#cameraEmpty').isVisible());assert(await p.locator('#zoomCamera').isHidden());report.checks++;}
else{assert(await p.locator('#cameraTime').isVisible());assert(await p.locator('#zoomCamera').isEnabled());assert(await p.locator('#expandCamera').isEnabled());if(mode==='previous')assert.match(await p.locator('#cameraNote').innerText(),/Previous image/);report.checks++;}
if(mode!=='previous'){const file=mode+'-'+theme+'-'+width+'.png';await p.screenshot({path:join(evidence,file),fullPage:true,animations:'disabled'});const b=await readFile(join(evidence,file));report.screenshots.push({file,bytes:b.length,sha256:sha(b)});}
}
assert.equal(await p.locator('#rows tr').count(),6);assert.equal(await p.locator('#value').innerText(),'−82°C');assert.match(await p.locator('#cw-triage .cw-triage-facts').innerText(),/79 or lower/);assert.match(await p.locator('#cw-triage .cw-triage-facts').innerText(),/Above alert setting/);assert.equal(await p.locator('#rows tr').first().locator('td').nth(1).innerText(),'82');assert.doesNotMatch(await p.locator('#chart').textContent(),/[−°]/);assert(await p.locator('#chart circle[data-row-index]').count()===3);await p.locator('#events .event>.cw-triage-small').first().click();assert(await p.locator('#cw-evidence-dialog').isVisible());await p.locator('#cw-evidence-close').click();report.checks++;
// A fresh check with no event must outrank an older interruption.
await p.evaluate(()=>{window.__cwRows.splice(0,6,{...window.__cwRows[1],time:Date.now()-4*86400000},{...window.__cwRows[5],time:Date.now()-204000,value:80,age:18.9,events:[]});window.__snapshotMode='none'});
await p.locator('#refresh').click();
const primary=p.locator('#cw-triage .cw-triage-action');
await p.waitForFunction(()=>document.querySelector('#value').textContent==='−80°C',null,{timeout:3000});
assert.match(await p.locator('#valueContext').innerText(),/OCR digits 80 · Sign and unit inferred/);
assert.equal(await primary.getAttribute('data-cw-evidence'),'1');
const history=p.locator('#events .event .cw-triage-small');
assert.match(await p.locator('#events').innerText(),/Monitoring interrupted/);
assert.equal(await history.getAttribute('data-cw-evidence'),'0');
await primary.click();
assert.match(await p.locator('#cw-evidence-details').innerText(),/AVAILABLE_ADVISORY/);
await p.locator('#cw-evidence-close').click();
await history.click();
assert.match(await p.locator('#cw-evidence-details').innerText(),/WOULD_ALERT_MONITORING_LOSS/);
await p.locator('#cw-evidence-close').click();
report.checks++;
assert.equal(errors.length,0,errors.join('|'));assert.equal(requests.length,0,requests.join('|'));report.checks++;report.cases.push({width,theme,...facts});await ctx.close();
}
}finally{await browser.close()}
await writeFile(join(evidence,'top-summary-checks.json'),JSON.stringify(report,null,2)+'\n');console.log('TOP_SUMMARY_PASS checks='+report.checks+' screenshots='+report.screenshots.length);
