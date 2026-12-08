import {chromium} from 'playwright-core';
import {readFile,mkdir,writeFile} from 'node:fs/promises';
import {existsSync} from 'node:fs';
import {resolve,join,dirname} from 'node:path';
import {fileURLToPath} from 'node:url';
import {createHash} from 'node:crypto';
import assert from 'node:assert/strict';
const root=resolve(dirname(fileURLToPath(import.meta.url)),'..');
const evidence=process.env.CW_EVIDENCE_DIR||resolve(root,'evidence/spatial-prototype');
const before=process.env.CW_BASELINE_HTML;if(!before)throw Error('CW_BASELINE_HTML required');
const exe=[process.env.CHROMIUM_PATH,'/usr/bin/chromium','/usr/bin/chromium-browser'].find(p=>p&&existsSync(p));if(!exe)throw Error('Chromium unavailable');
const sources={before:await readFile(before,'utf8'),after:await readFile(resolve(root,'../Index.html'),'utf8')};
const fixture=`<script>
(function(){
const t=Date.now(),fp='a'.repeat(16);
const old={time:t-600000,value:null,visibility:'TEMPORARILY_UNAVAILABLE',capture:'FRAME_DECODE_FAILED',events:['WOULD_ALERT_MONITORING_LOSS'],reason:'SYNTHETIC_LOSS',fingerprint:null};
const latest={time:t,value:82,visibility:'AVAILABLE_ADVISORY',capture:'INTEGRATED_CHECK_COMPLETE',events:['WOULD_REPORT_MONITORING_RESTORED'],reason:'SYNTHETIC_RECOVERY',fingerprint:fp,clockStatus:'CLOCK_AGE_CANDIDATE_OK',age:2};
const data={version:1,generatedAt:t,threshold:79,intervalMinutes:5,source:'synthetic-test',rows:[old,latest]};
window.__cwTestReads=0;
function run(ok,fail){return{withSuccessHandler:f=>run(f,fail),withFailureHandler:f=>run(ok,f),getFreezerDashboard(){window.__cwTestReads++;queueMicrotask(()=>ok(data))}}}
window.google={script:{run:run()}};
})();
</script>`;
await mkdir(evidence,{recursive:true});
const report={synthetic:true,viewports:[],screenshots:[],graphics:'unverified',checks:0};
const gpuArgs=process.env.CW_SOFTWARE_CAPTURE==='1'?['--disable-gpu']:['--enable-webgl','--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist'];
const browser=await chromium.launch({executablePath:exe,headless:true,timeout:15000,args:['--no-sandbox','--disable-dev-shm-usage','--disable-background-networking',...gpuArgs]});
async function shot(p,name){
 const path=join(evidence,name+'.png');let captureError=null;
 try{await p.screenshot({path,animations:'allow',timeout:6000});}
 catch(e){captureError=String(e.message).slice(0,200);try{const c=await p.context().newCDPSession(p);try{const out=await Promise.race([c.send('Page.captureScreenshot',{format:'png',fromSurface:false,captureBeyondViewport:false}),new Promise((_,reject)=>setTimeout(()=>reject(Error('CDP capture timeout')),5000))]);await writeFile(path,Buffer.from(out.data,'base64'));captureError=null;}finally{await c.detach();}}catch(e2){captureError+=' / '+String(e2.message).slice(0,160);}}
 const dom=await p.evaluate(()=>({title:document.title,renderer:document.querySelector('#cw-spatial')?.dataset.renderer||null,viewport:{width:innerWidth,height:innerHeight},monitorVisible:!!document.querySelector('#value')?.getClientRects().length,triage:document.querySelector('#cw-triage')?.innerText||null,focus:[...document.querySelectorAll('button[data-focus]')].map(b=>({label:b.innerText||b.textContent,pressed:b.getAttribute('aria-pressed')})),status:document.querySelector('#cw-deployment-status')?.textContent||null,roomPreview:document.querySelector('#preview svg')?.outerHTML||null}));
 await writeFile(join(evidence,name+'.json'),JSON.stringify({...dom,captureError},null,2)+'\\n');
 if(!captureError){const data=await readFile(path);report.screenshots.push({name:name+'.png',bytes:data.length,sha256:createHash('sha256').update(data).digest('hex')});}else{(report.captureFailures??=[]).push({name,error:captureError});}
}
try{
 for(const [width,height] of [[1024,900],[390,844]]){
  for(const name of ['before','after']){
   const context=await browser.newContext({viewport:{width,height},reducedMotion:'reduce',isMobile:width<500,hasTouch:width<500,deviceScaleFactor:1});
   const page=await context.newPage();const errors=[];page.on('pageerror',e=>errors.push(e.message));
   await page.setContent(sources[name].replace('<head>','<head>'+fixture),{waitUntil:'domcontentloaded',timeout:15000});
   await page.waitForFunction(()=>document.querySelector('#cw-triage .cw-triage-digits')?.textContent==='82',null,{timeout:8000});
   assert(await page.locator('#value').isVisible());assert.equal(await page.evaluate(()=>!!window.__COLDWATCH_SPATIAL__),false);report.checks++;
   const launcher=page.locator('#cw-launch-spatial');assert(await launcher.isVisible());assert.equal(await launcher.isDisabled(),false);
   await shot(page,name+'-'+width+'-monitor');
   await launcher.evaluate(b=>b.click());
   await page.waitForFunction(()=>!!window.__COLDWATCH_SPATIAL__||document.querySelector('#cw-deployment-status')?.dataset.state==='error',null,{timeout:10000});
   await page.waitForTimeout(150);
   const inspect=()=>page.evaluate(()=>{const root=document.querySelector('#cw-spatial'),canvas=root?.querySelector('.cw-canvas');const r=canvas?.getBoundingClientRect();return {renderer:root?.dataset.renderer||null,api:typeof window.__COLDWATCH_SPATIAL__,bodyClasses:document.body.className,active:root?.dataset.renderer==='ready'&&document.body.classList.contains('cw-spatial-enabled')&&!document.body.classList.contains('cw-2d-mode')&&!!r?.width&&!!r?.height,canvasSize:r?{w:r.width,h:r.height}:null,status:document.querySelector('#cw-deployment-status')?.textContent||'',workspace:window.__COLDWATCH_SPATIAL__?.getWorkspace()}});
   const state=await inspect();const record={name,width,height,...state};report.viewports.push(record);
   if(state.api==='object')report.checks++;else assert(await page.locator('#value').isVisible());
   if(name==='after'&&state.api==='object'){
    for(const focus of ['freezer','camera','display','room']){
     const button=page.locator('button[data-focus="'+focus+'"]');assert.equal(await button.count(),1);
     await button.evaluate(b=>b.click());assert.equal(await page.evaluate(()=>window.__COLDWATCH_SPATIAL__.getFocus()),focus);assert.equal(await button.getAttribute('aria-pressed'),'true');report.checks++;
     const now=await inspect();
     if(now.active){
      const view=await page.evaluate(()=>window.__COLDWATCH_SPATIAL__.cameraState());assert.equal(view.moving,false);assert(view.position?.every(Number.isFinite));assert(view.aspect>0);record.poseChecks=(record.poseChecks||0)+1;
     }
    }
    if((await inspect()).active){
     const size=await page.evaluate(()=>{const c=document.querySelector('.cw-canvas'),r=c.getBoundingClientRect(),s=window.__COLDWATCH_SPATIAL__.cameraState();return {aspect:s.aspect,expected:r.width/r.height,assets:window.__COLDWATCH_SPATIAL__.prototypeSummary(),perf:window.__COLDWATCH_SPATIAL__.performanceSnapshot()}});assert(Math.abs(size.aspect-size.expected)<.03);assert(size.assets.names.includes('CAMERA_ROOT'));record.geometry={meshes:size.assets.meshes,triangles:size.assets.triangles};record.headlessPerf=size.perf;report.checks++;
    }
   }
   const captureState=await inspect();record.captureState=captureState;
   if(captureState.active){await page.evaluate(()=>window.__COLDWATCH_SPATIAL__.captureFrame());await page.waitForTimeout(80);}
   await shot(page,name+'-'+width+(captureState.active?'-spatial':'-fallback'));
   record.afterCapture=await inspect();
   if(record.afterCapture.active){const toggle=page.locator('#cw-2d');assert(await toggle.isVisible());await toggle.evaluate(b=>b.click());}
   // A context loss or inactive baseline may have already restored the monitor.
   assert(await page.locator('#value').isVisible(),'2D monitor not available after spatial exit');report.checks++;
   assert.equal(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+1),true);assert.equal(errors.length,0,errors.join('|'));report.checks++;
   await context.close();
  }
 }
 report.graphics=report.viewports.filter(x=>x.name==='after').every(x=>x.captureState?.active&&x.afterCapture?.active)?'headless WebGL active during capture':'headless graphics unavailable or partial; fallback and DOM evidence distinguished';
 // Force missing WebGL support separately; no actual data requests.
 {const context=await browser.newContext({viewport:{width:390,height:844},reducedMotion:'reduce'});const p=await context.newPage();
  const forced=fixture.replace('</script>','Object.defineProperty(window,"WebGL2RenderingContext",{value:undefined,configurable:true});</script>');
  await p.setContent(sources.after.replace('<head>','<head>'+forced),{waitUntil:'domcontentloaded'});await p.waitForFunction(()=>document.querySelector('#cw-triage .cw-triage-digits')?.textContent==='82',null,{timeout:8000});
  await p.locator('#cw-launch-spatial').evaluate(b=>b.click());assert(await p.locator('#value').isVisible());assert.match(await p.locator('#cw-deployment-status').textContent(),/Monitoring remains available/);assert.equal(await p.evaluate(()=>!!window.__COLDWATCH_SPATIAL__),false);report.forcedFallback=true;report.checks++;await context.close();
 }
 // Supplemental actual asset geometry rendered through Three SVGRenderer, not WebGL.
 const context=await browser.newContext({viewport:{width:1000,height:760}});
 const page=await context.newPage();const previewErrors=[];page.on('pageerror',e=>previewErrors.push(e.message));
 await context.route('https://coldwatch-preview.invalid/**',async route=>{
  const u=new URL(route.request().url()),path=u.pathname;
  if(path==='/'){
   return route.fulfill({contentType:'text/html',body:`<!doctype html><html><head><meta charset="utf-8"><style>body{margin:0;background:#14252c;color:#e1ece8;font:16px system-ui}header{padding:20px 24px}h1{font-size:24px;margin:0 0 5px}p{margin:0;color:#b9cece}svg{display:block;margin:auto;border:1px solid #6c8286;border-radius:8px}</style><script type="importmap">{"imports":{"three":"/three/build/three.module.js","three/addons/":"/three/examples/jsm/"}}</script></head><body><header><h1>Coldwatch · procedural geometry preview</h1><p>CPU SVG projection, not WebGL / actual facility · synthetic concept only</p></header><main id="preview"></main><script type="module">
import * as T from 'three';import {SVGRenderer} from 'three/addons/renderers/SVGRenderer.js';import {makePrototypeAssets,cameraPose} from '/prototype.js';
const a=makePrototypeAssets(),scene=new T.Scene();scene.background=new T.Color('#15262c');scene.add(a.room,a.freezer,a.camera,new T.AmbientLight(0xffffff,1.3));const l=new T.DirectionalLight(0xffffff,2.2);l.position.set(-4,6,5);scene.add(l);
const display=new T.Mesh(new T.PlaneGeometry(.282,.161),new T.MeshBasicMaterial({color:'#0d252a'}));display.position.set(.29,1.72,.624);a.freezer.add(display);
const r=new SVGRenderer();r.setSize(950,625);r.setQuality('low');const c=new T.PerspectiveCamera(44,950/625,.1,60);const p=cameraPose('room',950/625);c.position.set(...p.position);c.lookAt(...p.target);r.render(scene,c);document.getElementById('preview').append(r.domElement);document.body.dataset.ready='yes';</script></body></html>`});
  }
  const pathOnDisk=path==='/prototype.js'?resolve(root,'src/scene/prototype.js'):path.startsWith('/three/')?resolve(root,'node_modules',path.slice(1)):null;
  if(!pathOnDisk||!existsSync(pathOnDisk))return route.abort();
  return route.fulfill({contentType:'text/javascript',body:await readFile(pathOnDisk,'utf8')});
 });
 try{
  await page.goto('https://coldwatch-preview.invalid/',{waitUntil:'domcontentloaded',timeout:15000});await page.waitForFunction(()=>document.body.dataset.ready==='yes',null,{timeout:15000});await shot(page,'after-cpu-geometry-preview');report.cpuGeometryPreview=true;
 }catch(e){report.cpuGeometryPreview=false;report.previewError=String(e.message).slice(0,140);report.previewPageErrors=previewErrors.slice(0,3)}
 await context.close();
}finally{await browser.close();await writeFile(join(evidence,'browser-evidence.json'),JSON.stringify(report,null,2)+'\n');}
console.log('PROTOTYPE_BROWSER '+JSON.stringify({checks:report.checks,screenshots:report.screenshots.length,graphics:report.graphics,cpuGeometryPreview:report.cpuGeometryPreview,viewports:report.viewports.map(x=>[x.name,x.width,x.renderer,x.captureState?.active,x.afterCapture?.active,x.poseChecks||0]),previewError:report.previewError,captureFailures:report.captureFailures?.length||0,forcedFallback:report.forcedFallback===true}));
