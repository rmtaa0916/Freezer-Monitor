import {chromium} from 'playwright-core';
import {readFile,writeFile} from 'node:fs/promises';
import assert from 'node:assert/strict';
const html=await readFile('dist/apps-script/Index.html','utf8');
const mock=`(()=>{const t=Date.now(),cv=document.createElement('canvas');cv.width=640;cv.height=360;const c=cv.getContext('2d');c.fillStyle='#182937';c.fillRect(0,0,640,360);c.fillStyle='#8ff8bc';c.font='bold 90px monospace';c.fillText('82',230,170);c.fillStyle='#fff';c.font='22px sans-serif';c.fillText('SYNTHETIC TEST IMAGE',180,300);const jpg=cv.toDataURL('image/jpeg').split(',')[1],fingerprint='aaaaaaaaaaaaaaaa';const rows=[{time:t-600000,value:83,visibility:'AVAILABLE_ADVISORY',capture:'INTEGRATED_CHECK_COMPLETE',fingerprint:'bbbbbbbbbbbbbbbb',age:4,events:[]},{time:t-300000,value:null,visibility:'TEMPORARILY_UNAVAILABLE',capture:'FRAME_DECODE_FAILED',age:5,events:['WOULD_ALERT_MONITORING_LOSS']},{time:t,value:82,visibility:'AVAILABLE_ADVISORY',capture:'INTEGRATED_CHECK_COMPLETE',fingerprint,age:9.1,events:['WOULD_REPORT_MONITORING_RESTORED']}];window.__mode='latest';const original=HTMLCanvasElement.prototype.getContext;HTMLCanvasElement.prototype.getContext=function(type,...a){return /^webgl/.test(type)?null:original.call(this,type,...a)};function runner(ok,fail){return {withSuccessHandler:f=>runner(f,fail),withFailureHandler:f=>runner(ok,f),getFreezerDashboard(){queueMicrotask(()=>{if(window.__mode==='error'){fail(new Error('synthetic failure'));return}let snapshot=window.__mode==='none'?null:{base64:jpg,fingerprint,loggedAt:t,matched:true,latest:window.__mode==='latest',clockOk:true,captureAt:t,updatedAt:t};ok({version:1,generatedAt:t,threshold:79,intervalMinutes:5,rows,snapshot,source:'synthetic'})})}}}window.google={script:{run:runner()}}})();`;
const fixture=html.replace('<head>','<head><script>'+mock+'</script>');
const browser=await chromium.launch({executablePath:'/usr/bin/chromium',headless:true,args:['--no-sandbox','--disable-dev-shm-usage','--disable-gpu']});
const report={synthetic:true,checks:0,viewports:[]};
try{
 for(const width of [390,1280]){
 const ctx=await browser.newContext({viewport:{width,height:900},reducedMotion:'reduce',serviceWorkers:'block'});
 const p=await ctx.newPage(),errors=[],external=[];
 p.on('pageerror',e=>errors.push(e.message));await ctx.route('**/*',r=>/^(data:|about:|blob:)/.test(r.request().url())?r.continue():(external.push(r.request().url()),r.abort()));
 await p.setContent(fixture,{waitUntil:'domcontentloaded'});
 await p.waitForFunction(()=>document.body.classList.contains('cw-spatial-enabled')&&document.querySelector('#cw-value')?.textContent==='−82°C');
 await p.waitForFunction(()=>document.querySelector('.cw-overview-camera img')?.naturalWidth===640);assert.match(await p.locator('.cw-overview-camera .cw-snapshot span').innerText(),/Latest image/);report.checks++;
 await p.screenshot({path:'evidence/spatial-utility-r04/overview-'+width+'.png',fullPage:true,animations:'disabled'});
 await p.getByRole('button',{name:'Inspect',exact:true}).click();
 assert.equal(await p.locator('.cw-hotspot-list').count(),0);assert(await p.locator('#cw-camera-inspection').isVisible());report.checks++;
 await p.waitForFunction(()=>document.querySelector('.cw-snapshot img')?.naturalWidth===640);
 assert.match(await p.locator('.cw-snapshot span').innerText(),/Latest image/);report.checks++;
 await p.locator('#cw-camera-zoom').click();assert.equal(await p.locator('#cw-camera-zoom').getAttribute('aria-pressed'),'true');assert(await p.locator('.cw-camera-viewport.is-zoomed').count());report.checks++;
 await p.locator('#cw-full-image').click();assert(await p.locator('#cameraDialog').isVisible());await p.locator('#closeCamera').click();report.checks++;
 await p.locator('#cw-camera-zoom').click();
 await p.screenshot({path:'evidence/spatial-utility-r04/inspect-'+width+'.png',fullPage:true,animations:'disabled'});
 await p.evaluate(()=>window.__mode='previous');await p.locator('#cw-refresh').click();await p.waitForFunction(()=>document.querySelector('.cw-snapshot span')?.textContent.includes('Previous image'));report.checks++;
 await p.evaluate(()=>window.__mode='none');await p.locator('#cw-refresh').click();await p.waitForFunction(()=>!!document.querySelector('.cw-no-snapshot'));report.checks++;
 await p.evaluate(()=>window.__mode='latest');await p.locator('#cw-refresh').click();await p.waitForFunction(()=>document.querySelector('.cw-snapshot img')?.naturalWidth===640);
 await p.getByRole('button',{name:'Telemetry',exact:true}).click();
 assert.equal(await p.locator('.cw-chart circle[data-row-index]').count(),2);assert.equal(await p.locator('.cw-history-list button').count(),3);report.checks++;
 const newest=p.locator('.cw-history-list [data-cw-evidence="2"]');await newest.click();assert(await p.locator('#cw-evidence-dialog').isVisible());assert(await p.locator('#cw-evidence-image').isVisible());await p.locator('#cw-evidence-close').click();report.checks++;
 await p.locator('.cw-history-list [data-cw-evidence="0"]').click();assert(await p.locator('#cw-evidence-image').isHidden());await p.locator('#cw-evidence-close').click();report.checks++;
 await p.getByRole('button',{name:'Replay',exact:true}).click();await p.locator('#cw-timeline').fill('1');assert.equal(await p.locator('.cw-replay-readout strong').innerText(),'—');assert.equal(await p.locator('#cw-value').innerText(),'−82°C');report.checks++;
 await p.getByRole('button',{name:'Overview',exact:true}).click();assert.equal(await p.locator('#cw-value').innerText(),'−82°C');assert.equal(await p.evaluate(()=>document.documentElement.scrollWidth>innerWidth+1),false);assert.deepEqual(errors,[]);assert.deepEqual(external,[]);report.checks++;
 report.viewports.push(width);await ctx.close();
 }
}finally{await browser.close()}
await writeFile('evidence/spatial-utility-r04/inspection.json',JSON.stringify(report,null,2)+'\n');console.log('INSPECTION_PASS',report.checks);
