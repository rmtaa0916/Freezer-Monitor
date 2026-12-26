import test from 'node:test';
import assert from 'node:assert/strict';
import * as T from 'three';
import { ROOM_ASSETS } from '../src/model/room-assets-data.js';
import { prepareRoomAssets,disposeRoomAssets } from '../src/model/room-assets.mjs';
import { ARCHITECTURE_TARGETS,roomPlan,MANUFACTURER_LAYOUT } from '../src/model/room-layout.mjs';
import { FURNITURE_LAYOUT,validPlacement,validSupport } from '../src/model/room-furniture-layout.mjs';
function fixture(){
 const scene=new T.Scene(),room=new T.Group();scene.add(room);
 room.userData.architectureMaterials={wall:new T.MeshStandardMaterial(),trim:new T.MeshStandardMaterial()};
 const plaque=new T.Object3D();plaque.name='LCP plaque';room.add(plaque);
 const camera=new T.PerspectiveCamera();
 let compileCount=0;const renderer={shadowMap:{enabled:false},compileAsync:async(g,c,s)=>{assert.equal(s,scene);assert.equal(c,camera);assert.equal(g.children.length,15);compileCount++}};
 return {scene,room,camera,renderer,plaque,compiled:()=>compileCount};
}
test('twelve reference-backed assets and fourteen placements load with no legacy geometry',async()=>{
 const f=fixture();const prepared=await prepareRoomAssets({...f,canRun:()=>true});
 assert.equal(prepared.names.length,12);assert.equal(prepared.group.children.length,15);assert.equal(f.room.children.length,1);assert.equal(f.compiled(),1);
 assert(f.plaque.visible);assert.equal(prepared.group.parent,null);
 let triangles=0,calls=0;prepared.group.traverse(o=>{if(o.isMesh){calls++;triangles+=(o.geometry.index?.count||o.geometry.attributes.position.count)/3}});
 assert.equal(triangles,137204);assert.equal(calls,85);
 for(const [name,f] of Object.entries(FURNITURE_LAYOUT)){const b=new T.Box3().setFromObject(prepared.group.getObjectByName(name));const exact={min:b.min.toArray(),max:b.max.toArray()};assert(validPlacement(exact,{floorFurniture:!!f.ground}),name);if(f.support)assert(validSupport(exact,f.support),name+" support");assert(exact.min.every((v,i)=>Math.abs(v-f.bounds.min[i])<.003));assert(exact.max.every((v,i)=>Math.abs(v-f.bounds.max[i])<.003));}
 const cabinet=prepared.group.getObjectByName('workstation');const finishes=new Set();cabinet.traverse(o=>{if(o.isMesh)finishes.add(o.material.name)});assert(finishes.has('blue_powder_coated_steel'));assert(finishes.has('light_powder_coated_steel'));assert(finishes.has('dark_phenolic_worktop'));assert(!finishes.has('copper_orange_baked_coating'));
 const plan=roomPlan();assert.deepEqual(plan.door,{x:[1.35,2.37],y:[.055,2.218]});assert.deepEqual(plan.window,{z:[-.52,.98],y:[1.26,2.26]});assert.equal(MANUFACTURER_LAYOUT.workstation.size[2],.6);assert.equal(plan.ceiling.length,5);
 f.room.add(prepared.group);
 assert(f.plaque.visible);assert(!f.room.getObjectByName("under-counter cabinet"));disposeRoomAssets(prepared.group);
});
test('missing architecture materials or canceled load refuses to expose incomplete assets',async()=>{
 const f=fixture();delete f.room.userData.architectureMaterials;
 await assert.rejects(prepareRoomAssets({...f,canRun:()=>true}),/material palette missing/);
 const g=fixture();await assert.rejects(prepareRoomAssets({...g,canRun:()=>false}),/interrupted/);
 assert(g.room.children.every(o=>o.visible));
});
