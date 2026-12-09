import {chromium} from 'playwright-core';
import {readFile,writeFile,mkdir,mkdtemp,rm} from 'node:fs/promises';
import {resolve,join} from 'node:path';
import {fileURLToPath,pathToFileURL} from 'node:url';
import {createHash} from 'node:crypto';
import assert from 'node:assert/strict';
import {WORKSPACES} from '../src/navigation/workspaces.js';
const root=resolve(fileURLToPath(new URL('..',import.meta.url)));
const source=await readFile(join(root,'src/app.js'),'utf8');
const start=source.indexOf('function addBox('),end=source.indexOf('function createScene()',start);
const ds=source.indexOf('function updateDisplay('),de=source.indexOf('function trendSvg(',ds);
assert(start>=0&&end>start&&ds>=0&&de>ds);
const scratch=await mkdtemp(join(root,'.haier-depth-preview-'));
const evidence=join(root,process.env.HAIER_PREVIEW_DIR||'evidence/biobank-architecture-t01');await mkdir(evidence,{recursive:true});
const hash=x=>createHash('sha256').update(x).digest('hex');
const base=await readFile(join(root,'base/Index.html'),'utf8');const logo=base.match(/<span class="mark"><img src="([^"]+)"/)[1];
const html='<!doctype html><html><head><meta charset="utf-8"><style>body{margin:0;background:#111e29;color:#e9eef0;font:16px Arial}header{padding:18px 24px}h1{margin:0 0 6px;font-size:23px}p{margin:0;color:#b2c1cb}canvas{display:block;margin:auto}</style><script type="importmap">{"imports":{"three":"../node_modules/three/build/three.module.js"}}</script></head><body><header><h1>Coldwatch | BIOBANK architecture</h1><p>CPU depth-buffer diagnostic — synthetic display; not WebGL or live telemetry</p></header><canvas width="900" height="760"></canvas><script type="module">'+
`import * as THREE from 'three';
let scene=new THREE.Scene(),quality={shadows:false},solidMeshes=[],hotspotSpecs=[],freezer,displayCanvas,displayContext,displayTexture;
const dashboard={latest:{value:82},readingAvailable:true};function invalidate(){}
`+source.slice(start,end)+source.slice(ds,de)+
`
const emblem=new Image();emblem.alt='Lung Center of the Philippines emblem';emblem.src=${JSON.stringify(logo)};await emblem.decode();const shell=document.createElement('div');shell.className='console';shell.hidden=true;shell.innerHTML='<div class="signature"><span class="mark"></span></div>';shell.querySelector('.mark').append(emblem);document.body.append(shell);
const draws=[];const oldDraw=CanvasRenderingContext2D.prototype.drawImage;CanvasRenderingContext2D.prototype.drawImage=function(...args){if(args[0]===emblem)draws.push(args.slice(1));return oldDraw.apply(this,args);};
createFreezer();createObservationCamera();const room=createLabEnvironment();CanvasRenderingContext2D.prototype.drawImage=oldDraw;window.logoDraws=draws;scene.updateMatrixWorld(true);
const canvas=document.querySelector('canvas'),ctx=canvas.getContext('2d'),W=canvas.width,H=canvas.height;
const camera=new THREE.PerspectiveCamera(35,W/H,.1,30);
const light=new THREE.Vector3(-.45,.8,1).normalize();
const bounds=new THREE.Box3().setFromObject(freezer),size=bounds.getSize(new THREE.Vector3());
const list=[];let triangles=0;
scene.traverse(o=>{if(o.isMesh&&!o.material.transparent){const g=o.geometry,p=g.attributes.position,uv=g.attributes.uv,m=o.material;const t=m.map?.image;let tex=null;if(t?.getContext){tex={w:t.width,h:t.height,bytes:t.getContext('2d').getImageData(0,0,t.width,t.height).data};}const col=m.color?.getHexString()||'ffffff';list.push({o,p,uv,index:g.index,col:[0,2,4].map(i=>parseInt(col.slice(i,i+2),16)),tex});triangles+=(g.index?.count||p.count)/3;}});
window.drawView=name=>{
 camera.fov=40;camera.updateProjectionMatrix();camera.position.set(...${JSON.stringify(WORKSPACES[0].position)});camera.lookAt(...${JSON.stringify(WORKSPACES[0].target)});camera.updateMatrixWorld(true);
 const face=room.getObjectByName('BIOBANK lettering and mounting detail');
 const ray=new THREE.Raycaster(),sample=new THREE.Vector3(),projected=new THREE.Vector3();
 const blockers=list.map(item=>item.o);let visiblePlaqueSamples=0,totalPlaqueSamples=0;
 for(const x of [-.88,-.44,0,.44,.88])for(const y of [-.34,0,.34]){
  sample.set(x,y,0);face.localToWorld(sample);projected.copy(sample).project(camera);totalPlaqueSamples++;
  if(Math.abs(projected.x)>1||Math.abs(projected.y)>1)continue;
  ray.set(camera.position,sample.clone().sub(camera.position).normalize());
  if(ray.intersectObjects(blockers,false)[0]?.object===face)visiblePlaqueSamples++;
 }
 let subtitleVisible=0;
 for(const x of [-.45,-.225,0,.225,.45]){
  sample.set(x,-.29,0);face.localToWorld(sample);projected.copy(sample).project(camera);
  if(Math.abs(projected.x)>1||Math.abs(projected.y)>1)continue;
  ray.set(camera.position,sample.clone().sub(camera.position).normalize());
  if(ray.intersectObjects(blockers,false)[0]?.object===face)subtitleVisible++;
 }
 const img=ctx.createImageData(W,H),pixels=img.data,depth=new Float32Array(W*H);depth.fill(Infinity);
 for(let y=0;y<H;y++){const t=y/H;for(let x=0;x<W;x++){const k=4*(y*W+x);pixels[k]=18+Math.round(7*t);pixels[k+1]=31+Math.round(12*t);pixels[k+2]=43+Math.round(15*t);pixels[k+3]=255;}}
 const v=new THREE.Vector3(),a=new THREE.Vector3(),b=new THREE.Vector3(),normal=new THREE.Vector3();
 let drawn=0;
 for(const {o,p,uv,index,col,tex} of list){if(name==='before'&&o.parent===room)continue;
  const vs=[];for(let j=0;j<p.count;j++){v.fromBufferAttribute(p,j).applyMatrix4(o.matrixWorld);const world=v.clone();v.project(camera);vs.push({x:(v.x*.5+.5)*W,y:(.5-v.y*.5)*H,z:v.z,world,u:uv?.getX(j)||0,v:uv?.getY(j)||0});}
  const n=index?.count||p.count;
  for(let i=0;i<n;i+=3){
   const A=vs[index?index.getX(i):i],B=vs[index?index.getX(i+1):i+1],C=vs[index?index.getX(i+2):i+2];
   if([A,B,C].some(v=>v.z< -1||v.z>1))continue;const den=(B.y-C.y)*(A.x-C.x)+(C.x-B.x)*(A.y-C.y);if(Math.abs(den)<.001)continue;
   a.subVectors(B.world,A.world);b.subVectors(C.world,A.world);normal.crossVectors(a,b).normalize();
   if(normal.dot(camera.position.clone().sub(A.world))<=0)continue;
   const shade=tex?1:.58+.40*Math.max(0,normal.dot(light));
   const x0=Math.max(0,Math.floor(Math.min(A.x,B.x,C.x))),x1=Math.min(W-1,Math.ceil(Math.max(A.x,B.x,C.x))),y0=Math.max(0,Math.floor(Math.min(A.y,B.y,C.y))),y1=Math.min(H-1,Math.ceil(Math.max(A.y,B.y,C.y)));
   for(let y=y0;y<=y1;y++)for(let x=x0;x<=x1;x++){
    const px=x+.5,py=y+.5,u=((B.y-C.y)*(px-C.x)+(C.x-B.x)*(py-C.y))/den,vv=((C.y-A.y)*(px-C.x)+(A.x-C.x)*(py-C.y))/den,w=1-u-vv;
    if(u<-.0001||vv<-.0001||w<-.0001)continue;
    const z=u*A.z+vv*B.z+w*C.z,k=y*W+x;if(z>=depth[k])continue;depth[k]=z;drawn++;
    let rgb=col;if(tex){const tu=u*A.u+vv*B.u+w*C.u,tv=u*A.v+vv*B.v+w*C.v,tx=Math.max(0,Math.min(tex.w-1,Math.floor(tu*tex.w))),ty=Math.max(0,Math.min(tex.h-1,Math.floor((1-tv)*tex.h))),q=4*(ty*tex.w+tx);rgb=[tex.bytes[q],tex.bytes[q+1],tex.bytes[q+2]];}
    const q=k*4;pixels[q]=rgb[0]*shade;pixels[q+1]=rgb[1]*shade;pixels[q+2]=rgb[2]*shade;
   }
  }
 }
 ctx.putImageData(img,0,0);let visible=0,navy=0,white=0;for(let i=0;i<depth.length;i++)if(Number.isFinite(depth[i])){visible++;const q=i*4;const r=pixels[q],g=pixels[q+1],b=pixels[q+2];if(b>r*1.25&&b>g*1.12&&r<100)navy++;if(r>160&&g>160&&b>160)white++;}
 return{name,subtitleVisible,visiblePlaqueSamples,totalPlaqueSamples,dimensionsM:size.toArray(),meshes:list.length,triangles,visiblePixels:visible,navyPixels:navy,whitePixels:white,depthWrites:drawn};
};const plaqueCanvas=room.getObjectByName('BIOBANK lettering and mounting detail').material.map.image;window.logoQuality={width:plaqueCanvas.width,height:plaqueCanvas.height,smoothing:plaqueCanvas.getContext('2d').imageSmoothingQuality};window.plaque=plaqueCanvas.toDataURL('image/png');const floorCanvas=room.getObjectByName('seamless epoxy laboratory floor').material.map.image,fx=floorCanvas.getContext('2d');
 window.floorSamples={rear:Array.from(fx.getImageData(128,1,1,1).data),open:Array.from(fx.getImageData(128,190,1,1).data),bench:Array.from(fx.getImageData(50,20,1,1).data)};
 window.previewReady=true;
`+'</script></body></html>';
const preview=join(scratch,'preview.html');await writeFile(preview,html);
let browser;
try{
 browser=await chromium.launch({executablePath:'/usr/bin/chromium',headless:true,timeout:12000,args:['--no-sandbox','--disable-dev-shm-usage','--disable-gpu','--allow-file-access-from-files']});
 const ctx=await browser.newContext({viewport:{width:940,height:850},deviceScaleFactor:1,serviceWorkers:'block'});
 const page=await ctx.newPage(),errors=[],external=[];
 page.on('pageerror',e=>errors.push(e.message));await ctx.route('**/*',r=>{const u=r.request().url();if(/^(file:|data:|blob:|about:)/.test(u))return r.continue();external.push(u);return r.abort();});
 await page.goto(pathToFileURL(preview).href,{waitUntil:'domcontentloaded',timeout:15000});await page.waitForFunction(()=>window.previewReady,null,{timeout:10000});
 const draws=await page.evaluate(()=>window.logoDraws);assert.equal(draws.length,1);assert(Math.abs(draws[0][0]+draws[0][2]/2-768)<.01&&Math.abs(draws[0][2]-440)<.01&&Math.abs(draws[0][3]/draws[0][2]-115/201)<.00001&&draws[0][1]+draws[0][3]<418);const logoQuality=await page.evaluate(()=>window.logoQuality);assert.deepEqual(logoQuality,{width:1920,height:800,smoothing:'high'});const floorSamples=await page.evaluate(()=>window.floorSamples);assert(floorSamples.rear[0]<floorSamples.open[0]);assert(floorSamples.bench[0]<floorSamples.open[0]);const views=[];const plaque=await page.evaluate(()=>window.plaque);await writeFile(join(evidence,'biobank-plaque.png'),Buffer.from(plaque.split(',')[1],'base64'));
 for(const name of ['after']){
 const f=await page.evaluate(n=>window.drawView(n),name);
 assert(f.visiblePixels>20000&&f.navyPixels>500&&f.whitePixels>4000&&f.triangles<=5400&&f.visiblePlaqueSamples===15&&f.subtitleVisible===5,JSON.stringify(f));
 const path=join(evidence,name+'.png');await page.screenshot({path,timeout:10000});const png=await readFile(path);views.push({...f,file:name+'.png',bytes:png.length,sha256:hash(png)});
 }
 assert.equal(errors.length,0,errors.join('|'));assert.equal(external.length,0,external.join('|'));
 await writeFile(join(evidence,'depth-preview.json'),JSON.stringify({mode:'CPU projection of actual biobank architecture and equipment; transparent contact shadows excluded; not native GPU quality',syntheticReading:'−82°C',sourceSha256:hash(source),logoSha256:hash(logo),logoDraws:draws,logoQuality,floorSamples,views,errors,external},null,2)+'\n');
 console.log('DEPTH_PREVIEW_PASS',views.map(f=>f.name+':'+f.visiblePixels+'/'+f.navyPixels+'/'+f.whitePixels).join(' '));
 await ctx.close();
}finally{await browser?.close();await rm(scratch,{recursive:true,force:true});}
