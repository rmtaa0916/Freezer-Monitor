// Offline geometry/texture review. This never opens or controls a browser.
import * as THREE from 'three';
import {createRequire} from 'node:module';
import {readFile,writeFile,mkdir} from 'node:fs/promises';
import {execFileSync} from 'node:child_process';
import {createHash} from 'node:crypto';
import assert from 'node:assert/strict';
import {WORKSPACES} from '../src/navigation/workspaces.js';
import {composeWorkspace} from '../src/navigation/camera-composition.js';
const require=createRequire(import.meta.url);
const {createCanvas,loadImage}=require(process.env.COLDWATCH_CANVAS_MODULE||'@napi-rs/canvas');
const base=process.env.COLDWATCH_VISUAL_BASE||'ada5571c44d9c8c7759eb5404d05f52f9872b77f';
const output='evidence/visual-environment-wm-b03';await mkdir(output,{recursive:true});
const current=await readFile('src/app.js','utf8'),previous=execFileSync('git',['show',base+':webapp/coldwatch/spatial/src/app.js'],{encoding:'utf8'});
const baseline=await readFile('base/Index.html','utf8'),logoUri=baseline.match(/<span class="mark"><img src="([^"]+)"/)[1];
const emblem=await loadImage(logoUri);if(!emblem.naturalWidth)Object.defineProperties(emblem,{naturalWidth:{value:emblem.width},naturalHeight:{value:emblem.height}});
const document={createElement:()=>createCanvas(300,150),querySelector:()=>emblem};
const hash=s=>createHash('sha256').update(s).digest('hex');
const protectedSource=s=>s.slice(s.indexOf('function createFreezer()'),s.indexOf('function createLabEnvironment('));
assert.equal(protectedSource(previous),protectedSource(current));
assert.equal(hash(logoUri),'320754c70aa06d49d848e9f857416d71e40dbf3774fac8a4be61fd1f6bcca174');
function createScene(source){
 const a=source.indexOf('function addBox('),b=source.indexOf('function createScene()',a),ds=source.indexOf('function updateDisplay('),de=source.indexOf('function trendSvg(',ds);
 const oldLights=source.includes('function createLabLighting()')?'createLabLighting();':source.slice(source.indexOf('  const hemi =',b),source.indexOf('  createLabEnvironment();',b));
 return new Function('THREE','document',`let scene=new THREE.Scene(),quality={shadows:false},solidMeshes=[],freezer,displayCanvas,displayContext,displayTexture,rimLight,gridLight,displayUpdates=0,activeWorkspace='overview';const dashboard={latest:{value:82},readingAvailable:true};function invalidate(){};${source.slice(a,b)}${source.slice(ds,de)}createFreezer();createObservationCamera();createLabEnvironment();${oldLights}scene.updateMatrixWorld(true);return scene;`)(THREE,document);
}
function render(scene,width,height){
 const camera=new THREE.PerspectiveCamera(40,width/height,.1,60),equipment=scene.children.filter(o=>/reference exterior|freezer-facing camera rig/.test(o.name));
 const pose=composeWorkspace(WORKSPACES[0],equipment.map(o=>new THREE.Box3().setFromObject(o)),camera.aspect);camera.position.set(...pose.position);camera.lookAt(...pose.target);camera.updateMatrixWorld(true);
 const canvas=createCanvas(width,height),ctx=canvas.getContext('2d'),frame=ctx.createImageData(width,height),pixels=frame.data,depth=new Float32Array(width*height);depth.fill(Infinity);
 for(let y=0;y<height;y++)for(let x=0;x<width;x++){const i=4*(y*width+x),t=y/height;pixels[i]=163-20*t;pixels[i+1]=182-22*t;pixels[i+2]=190-24*t;pixels[i+3]=255;}
 const list=[],textures=new Map();let triangles=0,meshes=0;
 scene.traverse(o=>{if(!o.isMesh||!o.visible)return;meshes++;const count=o.isInstancedMesh?o.count:1;triangles+=(o.geometry.index?.count||o.geometry.attributes.position.count)/3*count;
 for(let i=0;i<count;i++){let matrix=o.matrixWorld;if(o.isInstancedMesh){const local=new THREE.Matrix4();o.getMatrixAt(i,local);matrix=o.matrixWorld.clone().multiply(local);}list.push({object:o,matrix});}});
 list.sort((a,b)=>Number(a.object.material.transparent)-Number(b.object.material.transparent));
 const hemi=scene.children.find(o=>o.isHemisphereLight),key=scene.children.find(o=>o.isDirectionalLight),light=key.position.clone().normalize();
 for(const {object:o,matrix} of list){
  const geometry=o.geometry,p=geometry.attributes.position,uv=geometry.attributes.uv,n=geometry.attributes.normal,index=geometry.index,material=o.material;
  const normalMatrix=new THREE.Matrix3().getNormalMatrix(matrix),color=material.color.clone(),hex=color.getHexString(),baseColor=[0,2,4].map(i=>parseInt(hex.slice(i,i+2),16));
  const image=material.map?.image;let texture=null;if(image?.getContext){if(!textures.has(image))textures.set(image,{w:image.width,h:image.height,bytes:image.getContext('2d').getImageData(0,0,image.width,image.height).data});texture=textures.get(image);}
  const vertices=[];for(let i=0;i<p.count;i++){const world=new THREE.Vector3().fromBufferAttribute(p,i).applyMatrix4(matrix),view=world.clone().applyMatrix4(camera.matrixWorldInverse),projected=world.clone().project(camera);vertices.push({x:(projected.x+1)*width/2,y:(1-projected.y)*height/2,z:projected.z,w:-view.z,world,normal:n?new THREE.Vector3().fromBufferAttribute(n,i).applyMatrix3(normalMatrix).normalize():null,u:uv?.getX(i)||0,v:uv?.getY(i)||0});}
  for(let i=0;i<(index?.count||p.count);i+=3){
   const a=vertices[index?index.getX(i):i],b=vertices[index?index.getX(i+1):i+1],c=vertices[index?index.getX(i+2):i+2];if([a,b,c].some(v=>v.w<=0||Math.abs(v.z)>1))continue;
   const face=new THREE.Vector3().subVectors(b.world,a.world).cross(new THREE.Vector3().subVectors(c.world,a.world)).normalize();if(material.side!==THREE.DoubleSide&&face.dot(camera.position.clone().sub(a.world))<=0)continue;
   const denominator=(b.y-c.y)*(a.x-c.x)+(c.x-b.x)*(a.y-c.y);if(Math.abs(denominator)<.00001)continue;
   const left=Math.max(0,Math.floor(Math.min(a.x,b.x,c.x))),right=Math.min(width-1,Math.ceil(Math.max(a.x,b.x,c.x))),top=Math.max(0,Math.floor(Math.min(a.y,b.y,c.y))),bottom=Math.min(height-1,Math.ceil(Math.max(a.y,b.y,c.y)));
   for(let y=top;y<=bottom;y++)for(let x=left;x<=right;x++){
    const u=((b.y-c.y)*(x+.5-c.x)+(c.x-b.x)*(y+.5-c.y))/denominator,v=((c.y-a.y)*(x+.5-c.x)+(a.x-c.x)*(y+.5-c.y))/denominator,w=1-u-v;if(u<0||v<0||w<0)continue;
    const z=u*a.z+v*b.z+w*c.z,k=y*width+x;if(z>=depth[k])continue;
    const reciprocal=u/a.w+v/b.w+w/c.w,pu=u/a.w/reciprocal,pv=v/b.w/reciprocal,pw=w/c.w/reciprocal;
    let rgb=baseColor,alpha=material.opacity;
    if(texture){const tx=Math.max(0,Math.min(texture.w-1,Math.floor((pu*a.u+pv*b.u+pw*c.u)*texture.w))),ty=Math.max(0,Math.min(texture.h-1,Math.floor((1-(pu*a.v+pv*b.v+pw*c.v))*texture.h))),q=4*(ty*texture.w+tx);rgb=baseColor.map((c,i)=>c/255*texture.bytes[q+i]);alpha*=texture.bytes[q+3]/255;}
    const normal=a.normal?a.normal.clone().multiplyScalar(pu).addScaledVector(b.normal,pv).addScaledVector(c.normal,pw).normalize():face;
    const shade=material.isMeshBasicMaterial?1:Math.min(1.12,Math.max(.20,.25*hemi.intensity+.20*key.intensity*Math.max(0,normal.dot(light))));
    const q=k*4;for(let channel=0;channel<3;channel++)pixels[q+channel]=Math.min(255,rgb[channel]*shade)*alpha+pixels[q+channel]*(1-alpha);
    if(material.depthWrite!==false)depth[k]=z;
   }
  }
 }
 ctx.putImageData(frame,0,0);return {canvas,pixels,metrics:{meshes,triangles,textureCount:textures.size,pose,lights:scene.children.filter(o=>o.isLight).map(o=>({type:o.type,intensity:o.intensity}))}};
}
const views={};
for(const [name,source] of [['before',previous],['after',current]]){const result=render(createScene(source),1100,800);await writeFile(output+'/'+name+'.png',result.canvas.toBuffer('image/png'));views[name]=result;}
let changed=0,totalDifference=0;for(let i=0;i<views.after.pixels.length;i+=4){const delta=[0,1,2].reduce((sum,c)=>sum+Math.abs(views.after.pixels[i+c]-views.before.pixels[i+c]),0);totalDifference+=delta;if(delta>30)changed++;}
const fraction=changed/(1100*800);assert(fraction>.05,'The room treatment must visibly change more than five percent of software-preview pixels');
const sheet=createCanvas(2200,878),g=sheet.getContext('2d');g.fillStyle='#10232d';g.fillRect(0,0,2200,878);g.font='bold 25px sans-serif';g.fillStyle='#eef3f1';g.fillText('BEFORE',24,36);g.fillText('UPDATED ENVIRONMENT',1124,36);g.font='15px sans-serif';g.fillStyle='#b9cdd1';g.fillText('Software geometry / texture comparison — approximate lighting; native WebGL appearance remains unverified',24,65);g.drawImage(views.before.canvas,0,78);g.drawImage(views.after.canvas,1100,78);await writeFile(output+'/comparison.png',sheet.toBuffer('image/png'));
const report={mode:'Offline software rasterization of actual scene geometry and textures; approximate diffuse lighting, no WebGL/PBR/GPU or browser evidence',base,beforeSourceSha256:hash(previous),afterSourceSha256:hash(current),originalEmblemSha256:hash(logoUri),protectedEquipmentAndPlaqueSha256:hash(protectedSource(current)),changedPixelFraction:fraction,meanChannelDifference:totalDifference/(1100*800*3),before:views.before.metrics,after:views.after.metrics,nativeWebGLVerified:false};
assert.equal(report.after.triangles-report.before.triangles,204);assert.equal(report.after.meshes-report.before.meshes,6);
await writeFile(output+'/software-preview.json',JSON.stringify(report,null,2)+'\n');console.log(JSON.stringify(report,null,2));
