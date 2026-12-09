import test from 'node:test';
import assert from 'node:assert/strict';
import * as THREE from 'three';
import {EQUIPMENT_ACTIONS,registerEquipmentActions,pickEquipmentAction} from '../src/hud/equipment-actions.js';
import {readFileSync} from 'node:fs';
const source=readFileSync(new URL('../src/app.js',import.meta.url),'utf8');
const a=source.indexOf('function addBox('),b=source.indexOf('function createScene()',a);
const ctx={scale(x,y){assert.equal(x,1.25);assert.equal(y,1.25);},createLinearGradient:()=>({addColorStop(){}}),fillRect(){},fillText(){},createRadialGradient:()=>({addColorStop(){}})};
const doc={createElement:()=>({width:0,height:0,getContext:()=>ctx})};
const scene=new Function('THREE','document','let scene=new THREE.Scene(),quality={shadows:false},solidMeshes=[],freezer,displayCanvas,displayContext,displayTexture;function updateDisplay(){};'+source.slice(a,b)+';createFreezer();createObservationCamera();createLabEnvironment();scene.updateMatrixWorld(true);return scene;')(THREE,doc);
const {surfaces,anchors}=registerEquipmentActions(scene);
test('only controller and actual webcam surfaces are actionable',()=>{
 assert.deepEqual(EQUIPMENT_ACTIONS.map(a=>a.id),['display','camera']);
 assert.equal(anchors.get('camera').name,'camera shell');
 assert.equal(anchors.get('display').name,'controller face — advisory reading only');
 assert.equal(scene.getObjectByName('white insulated front door').userData.hotspot,undefined);
 assert.equal(scene.getObjectByName('navy compressor plinth').userData.hotspot,undefined);
 assert.equal(scene.getObjectByName('pedestal pole').userData.hotspot,undefined);
 const cam=new THREE.PerspectiveCamera(38,900/760,.1,60);
 cam.position.set(2.45,2.02,4.1);cam.lookAt(.30,.91,.40);cam.updateMatrixWorld(true);
 for(const [id,object] of anchors){
  const point=object.getWorldPosition(new THREE.Vector3()).project(cam);
  const ray=new THREE.Raycaster();ray.setFromCamera(new THREE.Vector2(point.x,point.y),cam);
  assert.equal(pickEquipmentAction(ray,surfaces),id);
 }
});
test('nearest noninteractive geometry blocks click-through',()=>{
 const ray=new THREE.Raycaster(new THREE.Vector3(0,0,4),new THREE.Vector3(0,0,-1));
 const cover=new THREE.Mesh(new THREE.BoxGeometry(1,1,1));cover.position.z=2;cover.updateMatrixWorld(true);
 const target=new THREE.Mesh(new THREE.BoxGeometry(1,1,1));target.userData.hotspot='camera';target.updateMatrixWorld(true);
 assert.equal(pickEquipmentAction(ray,[target,cover]),null);
 assert.equal(pickEquipmentAction(ray,[target]),'camera');
});
