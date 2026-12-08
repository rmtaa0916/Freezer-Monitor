import {chromium} from 'playwright-core';
import {readFile,writeFile,mkdir,mkdtemp,rm} from 'node:fs/promises';
import {resolve,join} from 'node:path';
import {pathToFileURL} from 'node:url';
import {createHash} from 'node:crypto';
import assert from 'node:assert/strict';
const root=resolve(new URL('..',import.meta.url).pathname);
const source=await readFile(join(root,'src/app.js'),'utf8');
const start=source.indexOf('function addBox('),end=source.indexOf('function createScene()',start);
assert(start>=0&&end>start);
const scratch=await mkdtemp(join(root,'.haier-cpu-preview-'));
const evidence=join(root,'evidence/haier-m07');
await mkdir(evidence,{recursive:true});
const hash=x=>createHash('sha256').update(x).digest('hex');
const html='<!doctype html><html><head><meta charset="utf-8"><style>body{margin:0;background:#111e29;color:#e9eef0;font:16px Arial}header{padding:18px 24px}h1{margin:0 0 6px;font-size:23px}p{margin:0;color:#b2c1cb}#view{margin:auto;width:900px;height:760px}</style><script type="importmap">{"imports":{"three":"../node_modules/three/build/three.module.js","three/addons/":"../node_modules/three/examples/jsm/"}}</script></head><body><header><h1>Haier DW-86L728JA | reference geometry</h1><p>CPU / SVG diagnostic preview — synthetic display; not a WebGL screenshot or live telemetry</p></header><div id="view"></div><script type="module">'+
`import * as THREE from 'three';import {SVGRenderer} from 'three/addons/renderers/SVGRenderer.js';
let scene=new THREE.Scene(),quality={shadows:false},solidMeshes=[],hotspotSpecs=[],freezer,displayCanvas,displayContext,displayTexture;
function updateDisplay(){}
`+source.slice(start,end)+
`
createFreezer();
freezer.traverse(o=>{if(o.isMesh){const m=o.material;if(m.isMeshStandardMaterial)o.material=new THREE.MeshLambertMaterial({color:m.color});else if(m.map)o.material=new THREE.MeshBasicMaterial({color:o.name==='reference nameplate'?'#edf1f1':'#11242e'});}});
scene.background=new THREE.Color('#192a38');
scene.add(new THREE.AmbientLight('#ffffff',1.05));
const light=new THREE.DirectionalLight('#ffffff',1.4);light.position.set(-3,5,5);scene.add(light);
const floor=new THREE.Mesh(new THREE.PlaneGeometry(6,6),new THREE.MeshLambertMaterial({color:'#263d49'}));floor.rotation.x=-Math.PI/2;floor.position.y=.05;scene.add(floor);
const renderer=new SVGRenderer();renderer.setSize(900,760);renderer.setQuality('high');document.querySelector('#view').appendChild(renderer.domElement);
const camera=new THREE.PerspectiveCamera(33,900/760,.1,30);
const bounds=new THREE.Box3().setFromObject(freezer),size=bounds.getSize(new THREE.Vector3());
let meshes=0,triangles=0;freezer.traverse(o=>{if(o.isMesh){meshes++;const p=o.geometry.attributes.position;triangles+=(o.geometry.index?.count||p.count)/3;}});
const label=(value,position,color,fontSize)=>{const p=new THREE.Vector3(...position).project(camera);const t=document.createElementNS('http://www.w3.org/2000/svg','text');t.setAttribute('x',p.x*450);t.setAttribute('y',-p.y*380);t.setAttribute('fill',color);t.setAttribute('font-size',fontSize);t.setAttribute('font-family','Arial');t.setAttribute('font-weight','bold');t.setAttribute('text-anchor','middle');t.textContent=value;renderer.domElement.appendChild(t);};
window.drawView=(name)=>{camera.position.set(...(name==='front'?[0,1.07,4.3]:[-2.65,1.85,4.25]));camera.lookAt(0,1.08,0);camera.updateMatrixWorld();renderer.render(scene,camera);label('−82°C',[-.09,1.345,.5],'#b1edda',17);label('Haier',[-.337,1.88,.45],'#174572',11);return {name,dimensionsM:size.toArray(),meshes,triangles,svgPaths:renderer.domElement.querySelectorAll('path').length};};
window.previewReady=true;
`+'</script></body></html>';
const preview=join(scratch,'preview.html');await writeFile(preview,html);
let browser;
try {
 browser=await chromium.launch({executablePath:'/usr/bin/chromium',headless:true,timeout:12000,args:['--no-sandbox','--disable-dev-shm-usage','--disable-gpu','--allow-file-access-from-files']});
 const ctx=await browser.newContext({viewport:{width:940,height:850},deviceScaleFactor:1,serviceWorkers:'block'});
 const page=await ctx.newPage(),errors=[],external=[];
 page.on('pageerror',e=>errors.push(e.message));await ctx.route('**/*',r=>{const u=r.request().url();if(/^(file:|data:|blob:|about:)/.test(u))return r.continue();external.push(u);return r.abort();});
 await page.goto(pathToFileURL(preview).href,{waitUntil:'domcontentloaded',timeout:15000});await page.waitForFunction(()=>window.previewReady,null,{timeout:10000});
 const views=[];
 for(const name of ['front','three-quarter']){
 const facts=await page.evaluate(n=>window.drawView(n),name);
 assert(facts.svgPaths>10&&facts.meshes<65&&facts.triangles<12000,JSON.stringify(facts));
 const path=join(evidence,name+'.png');await page.screenshot({path,timeout:10000});
 const png=await readFile(path);views.push({...facts,file:name+'.png',bytes:png.length,sha256:hash(png)});
 }
 assert.equal(errors.length,0,errors.join('|'));assert.equal(external.length,0,external.join('|'));
 await writeFile(join(evidence,'cpu-preview.json'),JSON.stringify({mode:'CPU SVG geometry diagnostic; no WebGL acceptance',syntheticReading:'−82°C',sourceSha256:hash(source),views,errors,external},null,2)+'\n');
 console.log('CPU_PREVIEW_PASS',JSON.stringify(views.map(v=>({name:v.name,dimensionsM:v.dimensionsM,meshes:v.meshes,triangles:v.triangles,svgPaths:v.svgPaths}))));
 await ctx.close();
}finally{await browser?.close();await rm(scratch,{recursive:true,force:true});}
