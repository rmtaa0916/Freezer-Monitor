import { chromium } from 'playwright-core';import {resolve} from 'node:path';import {pathToFileURL} from 'node:url';import {writeFile,mkdir} from 'node:fs/promises';
const out=resolve('evidence/realism');await mkdir(out,{recursive:true});
const browser=await chromium.launch({executablePath:process.env.CHROMIUM_PATH||'/tmp/chromium',headless:true,args:['--no-sandbox','--disable-dev-shm-usage','--enable-webgl','--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist','--in-process-gpu','--disable-background-networking','--disable-component-update','--disable-extensions'],timeout:30000});
const reports=[];
for(const [name,viewport,dpr] of [['desktop',{width:1440,height:1000},1],['mobile',{width:390,height:844},2.2]]){
 const context=await browser.newContext({viewport,deviceScaleFactor:dpr,isMobile:name==='mobile',hasTouch:name==='mobile',reducedMotion:'reduce'});await context.route(/https?:\/\//,r=>r.abort());const page=await context.newPage(),errors=[];
 page.on('pageerror',e=>errors.push(e.message));page.on('console',e=>{if(e.type()==='error')errors.push(e.text().slice(0,1000))});
 try{
 await page.goto(pathToFileURL(resolve('dist/Coldwatch-Spatial.html')).href,{waitUntil:'domcontentloaded'});
 await page.waitForFunction(()=>['ready','fallback'].includes(document.querySelector('#cw-spatial')?.dataset.roomAssets),null,{timeout:120000});
 const snap=()=>page.evaluate(()=>{const r=document.querySelector('#cw-spatial'),api=window.__COLDWATCH_SPATIAL__,g=document.querySelector('.cw-canvas').getContext('webgl2');api.captureFrame();return {room:r.dataset.roomAssets,count:+r.dataset.roomAssetCount,renderer:r.dataset.renderer,glError:g.getError(),lost:g.isContextLost(),perf:api.performanceSnapshot(),composition:api.compositionSnapshot(),stock:api.stockedShelfSnapshot()}});
 const before=await snap();if(before.room!=='ready'||before.count!==12||before.glError||before.lost)throw Error('asset commit/render failed');await page.screenshot({path:resolve(out,name+'-overview.png'),timeout:90000});
 await page.locator('#cw-panel-closeup').click();await page.waitForFunction(()=>document.querySelector('#cw-spatial').dataset.panelCloseup==='true');await snap();await page.locator('#cw-panel-closeup').click();await page.waitForFunction(()=>document.querySelector('#cw-spatial').dataset.panelCloseup==='false');
 const after=await snap(); if(after.glError||after.lost||errors.length)throw Error('WebGL or viewer error');reports.push({name,result:'PASS',before,after,errors});console.log(name,'PASS',before.count,before.perf.triangles,before.perf.drawCalls);
 }catch(e){reports.push({name,result:'FAIL',error:e.message,errors});console.log(name,'FAIL',e.message,errors);await page.screenshot({path:resolve(out,name+'-failed.png')}).catch(()=>{})}
 finally{await context.close();await writeFile(resolve(out,'viewer.json'),JSON.stringify(reports,null,2)+'\n')}
}
await browser.close();if(reports.some(r=>r.result!=='PASS'))process.exitCode=1;
