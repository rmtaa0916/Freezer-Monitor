import test from 'node:test';
import assert from 'node:assert/strict';
import * as T from 'three';
import {refineObservationRig,refineRoomArchitecture} from '../src/model/surrounding-architecture.js';
import {registerEquipmentActions} from '../src/hud/equipment-actions.js';
const material=(color='#aaaaaa')=>new T.MeshStandardMaterial({color});
const surface=(color)=>material(color);
function mesh(parent,name,g,p=[0,0,0]){
 const m=new T.Mesh(g,material());m.name=name;m.position.set(...p);parent.add(m);return m;
}
function rigFixture(){
 const scene=new T.Scene(),rig=new T.Group();rig.name='Illustrative freezer-facing camera rig';rig.position.set(1.30,.05,1.13);scene.add(rig);
 mesh(rig,'pedestal foot',new T.CylinderGeometry(.19,.22,.06,24),[0,.035,0]);
 mesh(rig,'pedestal pole',new T.CylinderGeometry(.026,.031,1.25,16),[0,.68,0]);
 mesh(rig,'pedestal foot collar',new T.CylinderGeometry(.047,.052,.065,16),[0,.10,0]);
 mesh(rig,'camera mount',new T.CylinderGeometry(.105,.105,.05,20),[0,1.32,0]);
 const head=new T.Group();head.name='Camera concept';head.position.y=1.43;rig.add(head);head.lookAt(new T.Vector3(-.09,1.36,.494));
 mesh(head,'camera shell',new T.SphereGeometry(.125,20,14),[0,.025,0]).scale.set(.95,1.12,.95);
 mesh(head,'camera base',new T.CylinderGeometry(.10,.11,.066,20),[0,-.084,0]);
 mesh(head,'camera housing joint',new T.CylinderGeometry(.10,.10,.009,20),[0,-.052,0]);
 mesh(head,'CAMERA_LENS',new T.SphereGeometry(.069,20,12),[0,.03,.101]).scale.set(1,.94,.36);
 mesh(head,'lens glass',new T.SphereGeometry(.029,16,10),[0,.03,.123]).scale.z=.35;
 for(const n of ['controller face — advisory reading only','recessed controller bezel'])mesh(scene,n,new T.BoxGeometry(.1,.1,.1));
 return {scene,rig,head};
}
const bounds=o=>new T.Box3().setFromObject(o);
function stats(group){let meshes=0,triangles=0;group.traverse(o=>{if(o.isMesh){meshes++;triangles+=(o.geometry.index?.count??o.geometry.attributes.position.count)/3;}});return {meshes,triangles};}
function finiteGeometries(group){
 group.traverse(o=>{if(o.isMesh){const p=o.geometry.getAttribute('position');assert.ok(p.count>0);for(let i=0;i<p.array.length;i++)assert.ok(Number.isFinite(p.array[i]));o.geometry.computeBoundingBox();assert.ok(!o.geometry.boundingBox.isEmpty());}});
}
test('camera sculpt retains operational action anchors, transforms, and framing envelope',()=>{
 const {scene,rig,head}=rigFixture(),baseline=stats(rig),before=bounds(rig),oldPosition=rig.position.clone(),headPose=head.quaternion.clone();
 const names=['camera shell','camera base','CAMERA_LENS','lens glass'],identities=names.map(n=>rig.getObjectByName(n));
 refineObservationRig(T,rig,surface);
 assert.deepEqual(rig.position.toArray(),oldPosition.toArray());assert.deepEqual(head.quaternion.toArray(),headPose.toArray());
 for(let i=0;i<names.length;i++)assert.equal(rig.getObjectByName(names[i]),identities[i]);
 const after=bounds(rig);assert.ok(after.min.distanceTo(before.min)<.027);assert.ok(after.max.distanceTo(before.max)<.027);
 const actions=registerEquipmentActions(scene);assert.equal(actions.anchors.get('camera'),identities[0]);
 for(const n of ['camera optical retainer','camera lens bevel','camera optical sensor left','camera optical sensor right'])assert.equal(rig.getObjectByName(n).userData.hotspot,'camera');
 assert.ok(actions.surfaces.includes(rig.getObjectByName('camera lens bevel')));
 const n=actions.surfaces.length;refineObservationRig(T,rig,surface);assert.equal(registerEquipmentActions(scene).surfaces.length,n);
 const measured=stats(rig);assert.ok(measured.meshes<=baseline.meshes+7);assert.ok(measured.triangles<=5000);console.log('Camera geometry:',baseline,'→',measured);
 finiteGeometries(rig);
});
test('architectural refinement keeps world positions, maps and open-cutaway bounds',()=>{
 const room=new T.Group();
 const original=[
  ['rear service door frame',[.94,2.13,.055],[1.86,1.12,-1.40]],['rear service door',[.83,2.02,.045],[1.86,1.08,-1.365]],
  ['door observation panel frame',[.43,.58,.022],[1.86,1.53,-1.332]],['frosted door observation panel',[.37,.52,.016],[1.86,1.53,-1.314]],['door lever',[.13,.035,.05],[1.51,1.06,-1.32]],['door stainless kick plate',[.72,.23,.012],[1.86,.27,-1.337]],
  ['side observation frame',[.075,1.06,1.88],[-3.455,1.76,.23]],['side observation glass',[.028,.89,1.70],[-3.402,1.76,.23]],
  ...[-2.45,1.65].flatMap(x=>[['linear light housing',[1.30,.098,.12],[x,2.76,-1.383]],['linear light diffuser',[1.23,.065,.025],[x,2.76,-1.309]]])];
 const previous=original.map(([n,size,p])=>{const m=mesh(room,n,new T.BoxGeometry(...size),p);return {m,position:m.position.clone(),material:m.material}});
 const untouched=mesh(room,'under-counter cabinet',new T.BoxGeometry(1,.8,.5),[-2.12,.49,-.98]),g=untouched.geometry;
 const baseline=stats(room),before=bounds(room);refineRoomArchitecture(T,room);const after=bounds(room);
 for(const x of previous){assert.deepEqual(x.m.position.toArray(),x.position.toArray());assert.equal(x.m.material,x.material);}
 assert.equal(untouched.geometry,g);assert.ok(after.min.distanceTo(before.min)<.005);assert.ok(after.max.distanceTo(before.max)<.005);
 const n=room.children.length;refineRoomArchitecture(T,room);assert.equal(room.children.length,n);
 assert.equal(room.children.filter(o=>o.isLight).length,0);const measured=stats(room);assert.ok(measured.meshes<=baseline.meshes+9);assert.ok(measured.triangles<=2500);console.log('Architecture geometry:',baseline,'→',measured);finiteGeometries(room);
});
