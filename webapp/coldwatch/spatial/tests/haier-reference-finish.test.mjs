import test from 'node:test';
import assert from 'node:assert/strict';
import * as THREE from 'three';
import {readFileSync} from 'node:fs';
const s=readFileSync(new URL('../src/app.js',import.meta.url),'utf8');
const a=s.indexOf('function addBox('),b=s.indexOf('function createScene()',a);
const noop=()=>{};
const ctx={fillRect:noop,fillText:noop};
const doc={createElement:()=>({width:0,height:0,getContext:()=>ctx})};
const g=new Function('THREE','document','let scene=new THREE.Scene(),quality={shadows:false},solidMeshes=[],hotspotSpecs=[],freezer,displayCanvas,displayContext,displayTexture;function updateDisplay(){};'+s.slice(a,b)+';createFreezer();return freezer;')(THREE,doc);
test('reference finish preserves exterior proportions and reduces meshes',()=>{
 const dim=new THREE.Box3().setFromObject(g).getSize(new THREE.Vector3());
 assert(Math.abs(dim.x-1.049)<.03&&Math.abs(dim.y-1.98)<.03&&Math.abs(dim.z-.98)<.04,JSON.stringify(dim));
 let meshes=0,triangles=0;g.traverse(o=>{if(o.isMesh){meshes++;const p=o.geometry.attributes.position;triangles+=(o.geometry.index?.count||p.count)/3;assert(p.array.every(Number.isFinite));}});
 assert(meshes<=30&&triangles<4000,JSON.stringify({meshes,triangles}));
 for(const name of ['left locking handle','navy horizontal control fascia','front air intake recess','white insulated front door','front service cover','controller face — advisory reading only'])assert(g.getObjectByName(name),name);
 for(const name of ['front ventilation louver bank','side ventilation louver bank']){
  const mesh=g.getObjectByName(name);assert(mesh);assert.equal(mesh.geometry.attributes.position.count,11*36);assert.equal(mesh.geometry.attributes.normal.count,11*36);
 }
});
