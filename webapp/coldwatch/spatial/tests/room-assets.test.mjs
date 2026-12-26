import test from 'node:test';
import assert from 'node:assert/strict';
import * as T from 'three';
import { ROOM_ASSETS } from '../src/model/room-assets-data.js';
import { prepareRoomAssets,disposeRoomAssets } from '../src/model/room-assets.mjs';
import { ARCHITECTURE_TARGETS,roomPlan,MANUFACTURER_LAYOUT } from '../src/model/room-layout.mjs';
import { FURNITURE_LAYOUT,validPlacement,validSupport } from '../src/model/room-furniture-layout.mjs';
function fixture(){
 const scene=new T.Scene(),room=new T.Group();scene.add(room);
 for(const a of ROOM_ASSETS)for(const n of a.replace)for(let i=0;i<(a.positions?.length||1);i++){const o=new T.Object3D();o.name=n;room.add(o)}
 for(const n of ARCHITECTURE_TARGETS){const o=new T.Mesh(new T.PlaneGeometry(1,1),new T.MeshStandardMaterial());o.name=n;room.add(o)}
 const plaque=new T.Object3D();plaque.name='LCP plaque';room.add(plaque);
 const camera=new T.PerspectiveCamera();
 let compileCount=0;const renderer={shadowMap:{enabled:false},compileAsync:async(g,c,s)=>{assert.equal(s,scene);assert.equal(c,camera);assert.equal(g.children.length,15);compileCount++}};
 return {scene,room,camera,renderer,plaque,compiled:()=>compileCount};
}
test('twelve reference-backed assets and fourteen placements load without hiding originals before commit',async()=>{
 const f=fixture();const prepared=await prepareRoomAssets({...f,canRun:()=>true});
 assert.equal(prepared.names.length,12);assert.equal(prepared.group.children.length,15);assert.equal(prepared.targets.length,26);assert.equal(f.compiled(),1);
 assert(prepared.targets.every(o=>o.visible));assert(!prepared.targets.includes(f.plaque));assert.equal(prepared.group.parent,null);
 let triangles=0,calls=0;prepared.group.traverse(o=>{if(o.isMesh){calls++;triangles+=(o.geometry.index?.count||o.geometry.attributes.position.count)/3}});
 assert.equal(triangles,137204);assert.equal(calls,85);
 for(const [name,f] of Object.entries(FURNITURE_LAYOUT)){const b=new T.Box3().setFromObject(prepared.group.getObjectByName(name));const exact={min:b.min.toArray(),max:b.max.toArray()};assert(validPlacement(exact,{floorFurniture:!!f.ground}),name);if(f.support)assert(validSupport(exact,f.support),name+" support");assert(exact.min.every((v,i)=>Math.abs(v-f.bounds.min[i])<.003));assert(exact.max.every((v,i)=>Math.abs(v-f.bounds.max[i])<.003));}
 const cabinet=prepared.group.getObjectByName('workstation');const finishes=new Set();cabinet.traverse(o=>{if(o.isMesh)finishes.add(o.material.name)});assert(finishes.has('blue_powder_coated_steel'));assert(finishes.has('light_powder_coated_steel'));assert(finishes.has('dark_phenolic_worktop'));assert(!finishes.has('copper_orange_baked_coating'));
 const plan=roomPlan();assert.deepEqual(plan.door,{x:[1.35,2.37],y:[.055,2.218]});assert.deepEqual(plan.window,{z:[-.52,.98],y:[1.26,2.26]});assert.equal(MANUFACTURER_LAYOUT.workstation.size[2],.6);assert.equal(plan.ceiling.length,5);
 f.room.add(prepared.group);prepared.targets.forEach(o=>o.visible=false);
 assert(f.plaque.visible);assert(prepared.targets.every(o=>!o.visible));disposeRoomAssets(prepared.group);
});
test('changed fallback geometry or canceled load refuses to replace anything',async()=>{
 const f=fixture();f.room.remove(f.room.children[0]);
 await assert.rejects(prepareRoomAssets({...f,canRun:()=>true}),/fallback geometry changed/);
 const g=fixture();await assert.rejects(prepareRoomAssets({...g,canRun:()=>false}),/interrupted/);
 assert(g.room.children.every(o=>o.visible));
});
