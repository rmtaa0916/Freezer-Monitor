import {chromium} from 'playwright-core';
import {readFile,writeFile} from 'node:fs/promises';
import assert from 'node:assert/strict';
const html=await readFile('dist/apps-script/Index.html','utf8');
const matrix=await readFile('tests/dashboard-matrix.mjs','utf8');
const mock=matrix.slice(matrix.indexOf('const mock = `')+14,matrix.indexOf('`;\nconst fixture'));
const fixture=html.replace('<head>','<head><script>const original=HTMLCanvasElement.prototype.getContext;HTMLCanvasElement.prototype.getContext=function(t,...a){return /^webgl/.test(t)?null:original.call(this,t,...a)};'+mock+'</script>');
const browser=await chromium.launch({executablePath:'/usr/bin/chromium',headless:true,args:['--no-sandbox','--disable-dev-shm-usage','--disable-gpu']});
const report={synthetic:true,mode:'layout-only ready-state simulation; not native WebGL evidence',checks:0,viewports:[]};
try{
 for(const [width,height] of [[360,780],[390,900],[640,800],[760,1000]]){
 const ctx=await browser.newContext({viewport:{width,height},reducedMotion:'reduce',serviceWorkers:'block'});
 const p=await ctx.newPage(),errors=[];p.on('pageerror',e=>errors.push(e.message));await ctx.route('**/*',r=>/^(data:|about:)/.test(r.request().url())?r.continue():r.abort());
 await p.setContent(fixture,{waitUntil:'domcontentloaded'});await p.waitForFunction(()=>document.body.classList.contains('cw-spatial-enabled')&&document.querySelector('#cw-value')?.textContent==='−82°C');
 await p.evaluate(()=>{document.querySelector('#cw-spatial').dataset.renderer='ready';document.querySelector('.cw-webgl-fallback').hidden=true;});
 for(const workspace of ['overview','inspect','telemetry','alerts','replay']){
 await p.evaluate(w=>window.__COLDWATCH_SPATIAL__.navigate(w,{noCamera:true}),workspace);
 const boxes=await p.evaluate(()=>{const selectors=['.cw-readout','.cw-canvas','.cw-view-controls','.cw-workspaces','.cw-panel'];return selectors.map(s=>{const b=document.querySelector(s).getBoundingClientRect();return {top:b.top,bottom:b.bottom,width:b.width,height:b.height}})});
 assert(boxes.every(b=>b.width>0&&b.height>0),JSON.stringify(boxes));
 for(let i=1;i<boxes.length;i++)assert(boxes[i-1].bottom<=boxes[i].top+1,JSON.stringify({workspace,boxes}));
 assert.equal(await p.locator('#cw-value').innerText(),'−82°C');assert(await p.locator('#cw-check-age').isVisible());assert(await p.locator('#cw-image-delay').isVisible());assert.equal(await p.evaluate(()=>document.documentElement.scrollWidth>innerWidth+1),false);report.checks++;
 if(workspace==='inspect'&&width===640)await p.screenshot({path:'evidence/spatial-portrait-q03/portrait-layout-simulation.png',fullPage:true,animations:'disabled'});
 }
 assert.deepEqual(errors,[]);report.viewports.push({width,height});await ctx.close();
 }
}finally{await browser.close()}
await writeFile('evidence/spatial-portrait-q03/layout.json',JSON.stringify(report,null,2)+'\n');console.log('PORTRAIT_LAYOUT_PASS',report.checks);
