import test from 'node:test';
import assert from 'node:assert/strict';
import * as T from 'three';
import {fitRoomShadow} from '../src/model/room-shadow-fit.mjs';
function setup(){
 const scene=new T.Scene(),key=new T.DirectionalLight();key.position.set(-3.5,5.2,4.1);key.shadow.mapSize.set(1024,1024);scene.add(key);
 const make=(name,dim,pos)=>{const mesh=new T.Mesh(new T.BoxGeometry(...dim),new T.MeshStandardMaterial());mesh.name=name;mesh.position.set(...pos);scene.add(mesh);return mesh;};
 const freezer=make('freezer',[1,2,1],[0,1,0]),camera=make('Illustrative freezer-facing camera rig',[.6,1.5,.6],[1.3,.75,1.13]),room=make('Illustrative cold-storage laboratory',[7,3.1,6.05],[0,1.605,1.575]);
 return {scene,key,freezer,camera,room,renderer:{shadowMap:{needsUpdate:false}}};
}
test('shadow projection covers all fixture bounds with pad, existing map size unchanged',()=>{
 const {scene,key,freezer,camera,room,renderer}=setup();assert(fitRoomShadow(scene,freezer,renderer,{shadows:true}));
 assert.equal(key.shadow.mapSize.x,1024);assert(renderer.shadowMap.needsUpdate);
 const c=key.shadow.camera;
 for(const o of [freezer,camera,room]){const b=new T.Box3().setFromObject(o);for(const x of [b.min.x,b.max.x])for(const y of [b.min.y,b.max.y])for(const z of [b.min.z,b.max.z]){const q=new T.Vector3(x,y,z).applyMatrix4(c.matrixWorldInverse).applyMatrix4(c.projectionMatrix);assert(Math.max(...q.toArray().map(Math.abs))<=1.00001)}}
});
test('invalid missing freezer or behind-light bounds preserve projection',()=>{
 const {scene,key,freezer,room,renderer}=setup();const c=key.shadow.camera,before=[c.left,c.right,c.top,c.bottom,c.near,c.far];
 assert.equal(fitRoomShadow(scene,null,renderer,{shadows:true}),false);
 room.position.copy(key.position).multiplyScalar(3);
 assert.equal(fitRoomShadow(scene,freezer,renderer,{shadows:true}),false);
 assert.deepEqual([c.left,c.right,c.top,c.bottom,c.near,c.far],before);
});
