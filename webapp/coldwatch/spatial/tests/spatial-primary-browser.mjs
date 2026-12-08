import {chromium} from 'playwright-core';
import {readFile,writeFile,mkdir} from 'node:fs/promises';
import assert from 'node:assert/strict';
const html=await readFile('dist/apps-script/Index.html','utf8');
const mock=await readFile('tests/dashboard-matrix.mjs','utf8');
const fixtureSource=mock.slice(mock.indexOf('const mock = `')+14,mock.indexOf('`;\nconst fixture'));
const fixture=html.replace('<head>','<head><script>const nativeCanvasContext=HTMLCanvasElement.prototype.getContext;HTMLCanvasElement.prototype.getContext=function(t,...a){return /^webgl/.test(t)?null:nativeCanvasContext.call(this,t,...a);};'+fixtureSource+'</script>');
const browser=await chromium.launch({executablePath:'/usr/bin/chromium',headless:true,args:['--no-sandbox','--disable-dev-shm-usage','--disable-gpu']});
const report={synthetic:true,graphics:'forced unavailable',checks:0,cases:[]};
try{
 for(const width of [390,1280]){
 const ctx=await browser.newContext({viewport:{width,height:900},reducedMotion:'reduce',serviceWorkers:'block'});
 await ctx.addInitScript(()=>{const g=HTMLCanvasElement.prototype.getContext;HTMLCanvasElement.prototype.getContext=function(type,...args){return /^webgl/.test(type)?null:g.call(this,type,...args);};});
 const page=await ctx.newPage(),errors=[],external=[];
 page.on('pageerror',e=>errors.push(e.message));await ctx.route('**/*',r=>/^(data:|about:)/.test(r.request().url())?r.continue():((external.push(r.request().url())),r.abort()));
 await page.setContent(fixture,{waitUntil:'domcontentloaded'});
 await page.waitForFunction(()=>!!window.__COLDWATCH_SPATIAL__&&document.body.classList.contains('cw-spatial-enabled')&&document.querySelector('#cw-value').textContent==='−82°C',null,{timeout:10000});
 assert(await page.locator('#cw-value').isVisible());assert(await page.locator('#cw-check-age').isVisible());assert.equal(await page.locator('#cw-image-delay').innerText(),'10.2 s');assert(!(await page.locator('.legacy-shell').isVisible()));report.checks++;
 const oldTable=await page.locator('#rows').innerHTML();
 for(const [state,value] of [['critical','−79°C'],['recovering','—'],['unavailable','—'],['delayed','—'],['stale','—'],['future','—'],['empty','—'],['error','—'],['normal','−82°C']]){
 await page.evaluate(s=>window.__cwSmoke.state=s,state);const before=await page.evaluate(()=>window.__cwSmoke.requests);await page.locator('#cw-refresh').click();await page.waitForFunction(n=>window.__cwSmoke.requests>n,before);await page.waitForFunction(v=>document.querySelector('#cw-value').textContent===v,value);report.checks++;
 }
 assert.equal(await page.locator('#rows').innerHTML(),oldTable,'Hidden history rendered during refresh');report.checks++;
 await page.locator('[data-workspace="telemetry"]').click();assert(await page.locator('#cw-history-filter').isVisible());await page.locator('[data-cw-hours="72"]').click();assert.equal(await page.locator('[data-cw-hours="72"]').getAttribute('aria-pressed'),'true');assert(await page.locator('.cw-history-list button').count()>0);report.checks++;
 await page.locator('#cw-history-filter').selectOption('unavailable');assert.equal(await page.locator('.cw-history-list button').count(),0);await page.locator('#cw-history-filter').selectOption('all');const dl=page.waitForEvent('download');await page.locator('#cw-history-export').click();assert.equal((await dl).suggestedFilename(),'freezer-spatial-observations.csv');report.checks++;
 await page.locator('.cw-history-list button').first().click();await page.waitForFunction(()=>document.querySelector('#cw-evidence-dialog')?.open);await page.locator('#cw-evidence-close').click();report.checks++;
 await page.locator('[data-workspace="inspect"]').click();assert(await page.locator('.cw-no-snapshot').isVisible());report.checks++;
 await page.locator('[data-workspace="overview"]').click();await page.screenshot({fullPage:true,path:'evidence/spatial-primary-p04/primary-'+width+'.png',timeout:10000});
 assert.equal(await page.evaluate(()=>document.documentElement.scrollWidth>innerWidth+1),false);assert.equal(errors.length,0,errors.join('|'));assert.equal(external.length,0,external.join('|'));report.checks++;
 await page.locator('#cw-2d').click();assert(await page.locator('#value').isVisible());report.checks++;
 report.cases.push({width,errors,external});await ctx.close();
 }
}finally{await browser.close();}
await writeFile('evidence/spatial-primary-p04/report.json',JSON.stringify(report,null,2)+'\n');console.log('SPATIAL_PRIMARY_PASS',report.checks);
