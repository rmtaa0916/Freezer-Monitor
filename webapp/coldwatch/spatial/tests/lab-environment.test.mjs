import test from 'node:test';
import assert from 'node:assert/strict';
import * as THREE from 'three';
import {readFileSync} from 'node:fs';
const s=readFileSync(new URL('../src/app.js',import.meta.url),'utf8');
const start=s.indexOf('function makeSurface('),end=s.indexOf('function createScene()',start);
const logo={complete:true,naturalWidth:200,naturalHeight:200};const draws=[];
const ctx={scale(x,y){assert.equal(x,1.25);assert.equal(y,1.25);},drawImage(...args){draws.push(args)},createLinearGradient:()=>({addColorStop(){}}),fillText(){},createRadialGradient:()=>({addColorStop(){}}),fillRect(){}};
const document={querySelector:()=>logo,createElement:()=>({width:0,height:0,getContext:()=>ctx})};
const room=new Function('THREE','document','let scene=new THREE.Scene();'+s.slice(start,end)+';return createLabEnvironment();')(THREE,document);
test('grounded laboratory room is static and inexpensive',()=>{
 let meshes=0,triangles=0;room.traverse(o=>{if(o.isMesh){meshes++;triangles+=(o.geometry.index?.count||o.geometry.attributes.position.count)/3*(o.isInstancedMesh?o.count:1);}});
 assert(meshes<=44&&triangles<=900,JSON.stringify({meshes,triangles}));
 assert(room.getObjectByName('seamless epoxy laboratory floor'));
 assert(room.getObjectByName('washable rear wall'));
 assert(room.getObjectByName('freezer floor contact'));
 assert(room.getObjectByName('BIOBANK brushed-metal plaque'));
 assert(room.getObjectByName('rear upper architectural rail'));
 assert(room.getObjectByName('side upper architectural rail'));
 assert(room.getObjectByName('bench washable backsplash'));
 assert(room.getObjectByName('bench institutional accent trim'));
 assert(room.getObjectByName('door stainless kick plate'));
 assert(room.getObjectByName('worktop front stainless edge'));
 const floor=room.getObjectByName('seamless epoxy laboratory floor');assert.equal(floor.material.map.image.width,256);assert.equal(floor.geometry.parameters.width,7);assert.equal(floor.geometry.parameters.height,6.05);
 assert.equal(floor.geometry.parameters.heightSegments,1);assert.equal(floor.geometry.parameters.widthSegments,1);
 assert.equal(floor.geometry.index.count,6);
 for(const name of ['rear upper architectural rail','rear coved skirting','bench washable backsplash'])assert.equal(room.getObjectByName(name).material.map.image.width,64);
 assert.equal(room.getObjectByName('linear light diffuser').material.map.image.height,32);
 assert.equal(room.getObjectByName('washable rear wall').material.map.image.height,256);
 assert.equal(room.getObjectByName('rear service door').material.map.image.width,128);
 for(const name of ['side observation glass','frosted door observation panel','under-counter cabinet','illustrative stainless worktop'])assert.equal(room.getObjectByName(name).material.map.image.width,128);
 assert.equal(room.getObjectByName('side observation glass').material.map.image.height,256);
 assert.equal(room.getObjectByName('camera floor contact').geometry.parameters.width,.73);
 assert.equal(room.getObjectByName('BIOBANK brushed-metal plaque').position.x,-2.45);
 const face=room.getObjectByName('BIOBANK lettering and mounting detail');assert.equal(face.material.map.image.width,1920);assert.equal(face.material.map.image.height,800);assert.equal(face.userData.hotspot,undefined);
 assert(room.getObjectByName('side observation glass'));assert(room.getObjectByName('rear service door'));
 assert.equal(room.getObjectByName('washable rear wall').material.side,THREE.FrontSide);
 assert.equal(room.getObjectByName('seamless epoxy laboratory floor').position.y,.055);
 assert(!s.includes('new THREE.GridHelper('));
});

test('new storage and freezer-bay details use six static batches and no operational hotspots',()=>{
 const batches=room.children.filter(o=>o.isInstancedMesh),parts=batches.flatMap(o=>o.userData.parts);
 assert.equal(batches.length,6);assert.equal(parts.length,17);
 assert(parts.some(p=>p.name==='freezer bay recessed backing'));
 assert(parts.some(p=>p.name==='tall laboratory storage carcass'));
 for(const mesh of batches){assert.equal(mesh.castShadow,false);assert.equal(mesh.userData.hotspot,undefined);assert.equal(mesh.geometry.index.count,36);}
});

test('laboratory lighting uses four lights and at most one bounded shadow map',()=>{
 const lighting=s.slice(s.indexOf('function createLabLighting()'),s.indexOf('function createScene()'));
 for(const shadows of [false,true]){
  const scene=new Function('THREE','let scene=new THREE.Scene(),quality={shadows:'+shadows+'},rimLight,gridLight;'+lighting+';createLabLighting();return scene;')(THREE);
  assert.equal(scene.children.length,4);assert.equal(scene.children.filter(o=>o.castShadow).length,shadows?1:0);
  const key=scene.getObjectByName('laboratory key light');assert.equal(key.shadow.mapSize.x,1024);
  assert(key.intensity/scene.getObjectByName('laboratory diffuse fill').intensity>2);
 }
});

test('original emblem centered above institution',()=>{assert.equal(draws.length,1);const [img,x,y,w,h]=draws[0];assert.equal(img,logo);assert.equal(x+w/2,768);assert.equal(h,310);assert(y+h<418);assert.equal(ctx.imageSmoothingEnabled,true);assert.equal(ctx.imageSmoothingQuality,'high');});
