import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import * as T from 'three';
import {mergeGeometries} from 'three/addons/utils/BufferGeometryUtils.js';
const model=readFileSync(new URL('../src/model/sculta17-model.js',import.meta.url),'utf8');
const app=readFileSync(new URL('../src/app.js',import.meta.url),'utf8');
const css=readFileSync(new URL('../src/styles.css',import.meta.url),'utf8');
test('virtual doors and slide rack follow original Sculta travel and interlocks',()=>{
 const joints=Array.from({length:5},()=>new T.Group()),rack=new T.Group();rack.position.z=-.032;let refreshes=0;
 const a=model.indexOf(' let opened=false,slot=-1,pulled=false,anim=0;'),b=model.indexOf(' return {group:f,setAdvisory',a);assert(a>=0&&b>a);
 const f=new Function('joints','rack','doorCable','refresh','cancelAnimationFrame','requestAnimationFrame',model.slice(a,b)+';return {doorState,toggleDoor,selectInner,slideRack,resetDoors};')(joints,rack,()=>{},()=>refreshes++,()=>{},()=>{throw Error('snap mode should not animate')});
 assert.deepEqual(f.doorState(),{opened:false,slot:-1,pulled:false});f.selectInner(2,true);assert.equal(f.doorState().slot,-1);
 f.toggleDoor(true);assert.equal(joints[0].rotation.y,2.04);
 for(const slot of [0,1,2,3]){f.selectInner(slot,true);assert.deepEqual(joints.slice(1).map(g=>g.rotation.y),[0,1,2,3].map(i=>i===slot?1.52:0));}
 f.selectInner(1,true);f.slideRack(true);assert.equal(rack.position.z,.42);f.selectInner(3,true);assert.equal(rack.position.z,-.032);
 f.selectInner(1,true);f.slideRack(true);f.toggleDoor(true);assert(joints.every(g=>g.rotation.y===0));assert.equal(rack.position.z,-.032);assert.equal(f.doorState().opened,false);assert(refreshes>5);
});
test('batching keeps separate hinge groups, rack and dynamic wire geometry',()=>{
 const root=new T.Group(),outer=new T.Group(),inner=new T.Group(),rack=new T.Group(),material=new T.MeshStandardMaterial();root.add(outer,inner,rack);
 outer.position.x=.48;inner.position.x=.389;rack.position.z=-.032;
 for(const p of [root,outer,inner,rack])for(const x of [-.2,.2]){const mesh=new T.Mesh(new T.BoxGeometry(.1,.1,.1),material);mesh.position.x=x;p.add(mesh)}
 const cable=new T.Mesh(new T.BoxGeometry(.01,.01,.01),material);cable.name='virtual door harness';root.add(cable);
 const a=model.indexOf('function batchOpaqueSurfaces('),b=model.indexOf('export async function loadScultaAppliance',a);assert(a>=0&&b>a);
 const batch=new Function('T','mergeGeometries',model.slice(a,b)+';return batchOpaqueSurfaces;')(T,mergeGeometries);
 const stats=batch(root,[outer,inner,rack]);assert.equal(stats.before,9);assert.equal(stats.after,5);
 assert.equal(outer.children.length,1);assert.equal(inner.children.length,1);assert.equal(rack.children.length,1);assert.equal(cable.parent,root);
 const prior=new T.Box3().setFromObject(outer).getCenter(new T.Vector3());outer.rotation.y=2.04;outer.position.z=.436;root.updateMatrixWorld(true);
 assert(prior.distanceTo(new T.Box3().setFromObject(outer).getCenter(new T.Vector3()))>.1);
 assert.equal(inner.rotation.y,0);assert.equal(rack.position.z,-.032);
});
test('camera and temperature-history controls are docked outside the projected canvas and preserve actions',()=>{
 assert.match(app,/class="cw-equipment-dock"[\s\S]*?data-hotspot="display"[\s\S]*?data-hotspot="camera"/);
 assert.match(app,/function positionHotspots\(\) \{\}/);
 assert.match(app,/querySelectorAll\('\.cw-equipment-dock \[data-hotspot\]'\).*showHotspot/);
 assert.match(css,/\.cw-virtual-door-controls\[hidden\][\s\S]*?\.cw-hotspots\{display:none!important\}/);
 assert.match(app,/Virtual model controls · not physical device controls/);
});

test('physical compartments are numbered from top to bottom and dock contrast is embedded in the engine',()=>{assert.match(app,/<option value="3">Compartment 1 \(top\)<\/option>[\s\S]*?<option value="0">Compartment 4 \(bottom\)<\/option>/);assert.match(app,/equipmentStyle\.id='cw-v17-equipment-style'/);assert.match(app,/background:#17333d!important;color:#f0f7f7!important/);});
