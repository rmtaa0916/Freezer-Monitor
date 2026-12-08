import {chromium} from 'playwright-core';
import {readFile} from 'node:fs/promises';import {existsSync} from 'node:fs';import {join,resolve} from 'node:path';
import {fileURLToPath} from 'node:url';import assert from 'node:assert/strict';
const exe=[process.env.CHROMIUM_PATH,'/usr/bin/chromium','/usr/bin/chromium-browser','/usr/bin/google-chrome'].find(p=>p&&existsSync(p));const html=await readFile(process.env.CW_TEST_DIR ? join(process.env.CW_TEST_DIR,'Index.html') : resolve(fileURLToPath(new URL('../..',import.meta.url)),'Index.html'),'utf8');
const mock=`<script>
const t=Date.now(),fp='a'.repeat(16),other='b'.repeat(16);
const row=(time,value,events=[],reason='NO_ERROR',extra={})=>({time,value,events,visibility:value===null?'TEMPORARILY_UNAVAILABLE':'AVAILABLE_ADVISORY',capture:value===null?'FRAME_DECODE_FAILED':'INTEGRATED_CHECK_COMPLETE',fingerprint:value===null?null:fp,clock:null,clockStatus:'CLOCK_AGE_CANDIDATE_OK',alignment:'ALIGNMENT_OK',digit:'ADVISORY_CANDIDATE',reason,age:2,...extra});
const old=row(t-300000,79,['WOULD_ALERT_AT_OR_BELOW_THRESHOLD','ADVISORY_EMAIL_SUBMITTED'],'THRESHOLD_TEST',{fingerprint:other});
const normal=row(t,82,['HEALTH_EMAIL_SUBMITTED'],'NORMAL_TEST');
const stale=row(t-20*60000,82,[],'STALE_TEST');
const unavailable=row(t,null,['WOULD_ALERT_MONITORING_LOSS'],'CAPTURE_UNAVAILABLE');
const recovery=row(t,81,['WOULD_REPORT_MONITORING_RESTORED'],'RECOVERY_TEST');
const snapshot=r=>({base64:'iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAwMCAO+a5ZkAAAAASUVORK5CYII=',fingerprint:r.fingerprint,loggedAt:r.time,matched:true,latest:true,updatedAt:t,captureAt:t,clockOk:true});
window.__fixture={mode:'normal',reads:0};
window.__dataFor=()=>{let r=({normal,stale,unavailable,recovery,threshold:row(t,79,['WOULD_ALERT_AT_OR_BELOW_THRESHOLD'],'THRESHOLD_CURRENT')})[window.__fixture.mode]||normal;return {version:1,generatedAt:Date.now(),threshold:79,intervalMinutes:5,source:'synthetic',rows:window.__fixture.mode==='stale'?[r]:[old,r],snapshot:window.__fixture.mode==='unavailable'?snapshot(old):snapshot(r)}};
function runner(ok,fail){return {withSuccessHandler:f=>runner(f,fail),withFailureHandler:f=>runner(ok,f),getFreezerDashboard(){window.__fixture.reads++;queueMicrotask(()=>window.__fixture.mode==='error'?fail(Error('TEST')):ok(window.__dataFor()))}}}
window.google={script:{run:runner()}};
</script>`;
const fixture=html.replace('<head>','<head>'+mock.replace('window.__fixture={mode:',`const pairedStart=row(t-15*60000,null,['WOULD_ALERT_MONITORING_LOSS'],'LOSS_MARKER');const pairedMid=row(t-10*60000,null,[],'MID_FAILURE');const pairedEnd=row(t,81,['WOULD_REPORT_MONITORING_RESTORED'],'RESTORE_MARKER');window.__fixture={mode:`).replace("rows:window.__fixture.mode==='stale'?[r]:[old,r]","rows:window.__fixture.mode==='paired'?[pairedStart,pairedMid,pairedEnd]:window.__fixture.mode==='stale'?[r]:[old,r]").replace("snapshot:window.__fixture.mode==='unavailable'?snapshot(old):snapshot(r)","snapshot:window.__fixture.mode==='paired'?snapshot(pairedEnd):window.__fixture.mode==='unavailable'?snapshot(old):snapshot(r)"));
const b=await chromium.launch({executablePath:exe,headless:true,timeout:12000,args:['--no-sandbox','--disable-dev-shm-usage','--disable-gpu','--disable-background-networking']});
let cases=0;
try{
for(const width of [390,1024]){
 const p=await b.newPage({viewport:{width,height:900}});let errors=[];p.on('pageerror',e=>errors.push(e.message));
 await p.setContent(fixture,{waitUntil:'domcontentloaded',timeout:15000});
 const txt=async q=>(await p.locator(q).textContent()).trim();
 const expect=async(q,value)=>assert.equal(await txt(q),value,q);
 const refresh=async mode=>{await p.evaluate(m=>window.__fixture.mode=m,mode);await p.locator('#refresh').click();await p.waitForTimeout(80)};
 await p.waitForFunction(()=>document.querySelector('#cw-triage .cw-triage-digits')?.textContent==='82');
 const panel='#cw-incidents';
 assert.match(await txt(panel),/No recorded recovery/);cases++;
 await refresh('stale');assert.match(await txt(panel),/No incident markers/);assert.equal(await p.locator(panel+' details').count(),0);cases++;
 await refresh('unavailable');assert.match(await txt(panel),/Monitoring interruption/);assert.match(await txt(panel),/No recorded recovery/);cases++;
 await refresh('recovery');assert.match(await txt(panel),/Recovery only/);cases++;
 await refresh('paired');const detail=p.locator(panel+' details').first();await detail.locator('summary').click();
 assert.match(await detail.textContent(),/Recorded recovery/);assert.match(await detail.textContent(),/15.0 min/);assert.match(await detail.textContent(),/Evidence is incomplete/);assert.equal(await detail.locator('.cw-incident-evidence').count(),3);cases++;
 await detail.locator('.cw-incident-evidence').first().click();assert.match(await txt('#cw-evidence-details'),/LOSS_MARKER/);assert(await p.locator('#cw-evidence-image').isHidden());await p.locator('#cw-evidence-close').click();cases++;
 await detail.locator('.cw-incident-evidence').last().click();assert.match(await txt('#cw-evidence-details'),/RESTORE_MARKER/);assert(await p.locator('#cw-evidence-image').isVisible());await p.locator('#cw-evidence-close').click();cases++;
 await refresh('paired');assert.equal(await detail.getAttribute('open'),'');cases++;
 await p.locator('#cw-launch-spatial').click();await p.waitForTimeout(400);assert.equal(await p.evaluate(()=>typeof window.__COLDWATCH_SPATIAL__),'object');
 await p.evaluate(()=>window.__COLDWATCH_SPATIAL__.navigate('alerts'));await p.waitForTimeout(80);assert.match(await txt('#cw-spatial-incidents'),/Recorded recovery/);assert.equal(await p.locator('#cw-spatial-incidents').getAttribute('hidden'),null);cases++;
 await p.evaluate(()=>window.__COLDWATCH_SPATIAL__.navigate('overview'));await p.waitForTimeout(80);assert.notEqual(await p.locator('#cw-spatial-incidents').getAttribute('hidden'),null);cases++;
 assert.equal(errors.length,0,errors.join('|'));assert.equal(await p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+1),true);cases++;await p.close();
}
console.log('INCIDENT_BROWSER_PASS cases='+cases+' viewports=390,1024 synthetic_only=true');
}finally{await b.close()}