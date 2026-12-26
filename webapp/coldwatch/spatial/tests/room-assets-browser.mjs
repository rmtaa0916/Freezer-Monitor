import {chromium} from 'playwright-core';
import {pathToFileURL} from 'node:url';
import {resolve} from 'node:path';
const html=resolve('dist/Coldwatch-Spatial.html');
const out=process.argv[2];
const browser=await chromium.launch({executablePath:process.env.CHROMIUM_PATH||'/usr/bin/chromium',headless:true,args:['--no-sandbox','--disable-dev-shm-usage','--enable-webgl','--use-gl=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist']});
try{
 for(const [name,viewport,mobile] of [['desktop',{width:1440,height:1000},false],['mobile',{width:390,height:844},true]]){
  const context=await browser.newContext({viewport,deviceScaleFactor:1,isMobile:mobile,hasTouch:mobile});const page=await context.newPage();
  page.on('pageerror',e=>console.error('PAGE_ERROR',e.message));page.on('console',m=>{if(m.type()==='warning'&&m.text().includes('room assets')) console.error('ROOM_WARNING',m.text())});
  await page.goto(pathToFileURL(html).href,{waitUntil:'domcontentloaded'});
  await page.waitForFunction(()=>['ready','fallback'].includes(document.querySelector('#cw-spatial')?.dataset.roomAssets),{},{timeout:45000});
  const state=await page.evaluate(()=>({roomAssets:document.querySelector('#cw-spatial').dataset.roomAssets,count:document.querySelector('#cw-spatial').dataset.roomAssetCount,renderer:document.querySelector('#cw-spatial').dataset.renderer,model:document.querySelector('#cw-spatial').dataset.model,stock:window.__COLDWATCH_SPATIAL__.stockedShelfSnapshot(),layout:document.documentElement.scrollWidth<=innerWidth+1}));
  if(state.roomAssets!=='ready'||state.count!=='5'||state.renderer!=='ready'||!state.stock.room||!state.stock.cameraRig||!state.layout)throw Error(JSON.stringify(state));
  await page.waitForFunction(()=>['ready','legacy-fallback'].includes(document.querySelector('#cw-spatial').dataset.model),{},{timeout:45000});
  await page.evaluate(()=>window.__COLDWATCH_SPATIAL__.captureFrame());
  await page.screenshot({path:resolve(out,name+'-room.png'),fullPage:true});
  console.log(name,JSON.stringify(await page.evaluate(()=>({roomAssets:document.querySelector('#cw-spatial').dataset.roomAssets,model:document.querySelector('#cw-spatial').dataset.model,stock:window.__COLDWATCH_SPATIAL__.stockedShelfSnapshot()}))));
  await context.close();
 }
}finally{await browser.close()}
