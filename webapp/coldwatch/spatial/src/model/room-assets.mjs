import * as T from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { mergeGeometries } from 'three/addons/utils/BufferGeometryUtils.js';
import { ROOM_ASSETS } from './room-assets-data.js';
import { ARCHITECTURE_TARGETS, assembleRoomArchitecture } from './room-layout.mjs';
import { createOptics } from './room-reference-optics.mjs';
import {loadRoomAO,applyRoomAO} from './room-ao.mjs';

const idle=()=>new Promise(resolve=>typeof requestIdleCallback==='function'?requestIdleCallback(resolve,{timeout:140}):setTimeout(resolve,16));
export function disposeRoomAssets(group){
 const geometry=new Set(),materials=new Set();
 group.traverse(o=>{if(o.isMesh){geometry.add(o.geometry);for(const m of Array.isArray(o.material)?o.material:[o.material])materials.add(m)}});
 geometry.forEach(g=>g?.dispose());materials.forEach(m=>m?.dispose());
 group.userData.roomOptics?.dispose();delete group.userData.roomOptics;for(const t of group.userData.aoTextures||[])t.dispose();delete group.userData.aoTextures;
}
async function parseModel(encoded){
 const bytes=Uint8Array.from(atob(encoded),c=>c.charCodeAt(0));
 const data=await new Response(new Blob([bytes]).stream().pipeThrough(new DecompressionStream('gzip'))).arrayBuffer();
 const source=(await new GLTFLoader().parseAsync(data,'')).scene;
 source.updateMatrixWorld(true);
 const buckets=new Map(),batch=new T.Group();
 const originals=new Set();
 try {
  source.traverse(o=>{
   if(!o.isMesh)return;
   if(Array.isArray(o.material)||o.isSkinnedMesh||o.morphTargetInfluences)throw new Error('Unexpected room asset mesh');
   originals.add(o.geometry);
   const list=buckets.get(o.material)||[];
   list.push(o.geometry.clone().applyMatrix4(o.matrixWorld));buckets.set(o.material,list);
  });
  for(const [material,parts] of buckets){
   const geometry=mergeGeometries(parts);
   if(!geometry)throw new Error('Room material batch failed');
   batch.add(new T.Mesh(geometry,material));
  }
  return batch;
 }catch(error){disposeRoomAssets(batch);disposeRoomAssets(source);throw error}
 finally{
  for(const g of originals)g.dispose();
  for(const parts of buckets.values())for(const g of parts)g.dispose();
 }
}
export async function prepareRoomAssets({room,renderer,camera,scene,canRun}){
 const group=new T.Group();group.name='Detailed architectural room assets';
 const replacements=new Set([...ROOM_ASSETS.flatMap(a=>a.replace),...ARCHITECTURE_TARGETS]);
 const targets=room.children.filter(o=>replacements.has(o.name));
 if(targets.length!==26||[...replacements].some(n=>!targets.some(o=>o.name===n)))throw new Error('Room fallback geometry changed');
 group.userData.roomOptics=createOptics({roomMode:true});group.userData.aoTextures=[];
 try{
  group.add(assembleRoomArchitecture(room));
  for(const asset of ROOM_ASSETS){
   await idle();if(!canRun())throw new Error('Room asset loading interrupted');
   const model=await parseModel(asset.gzip);
   model.name=asset.name;
   const size=new T.Box3().setFromObject(model).getSize(new T.Vector3()).toArray();
   if(size.some((v,i)=>!Number.isFinite(v)||Math.abs(v-asset.size_m[i])>.003)) {disposeRoomAssets(model);throw new Error('Room asset bounds mismatch: '+asset.name)}
   group.userData.roomOptics.apply(model,{furniture:asset.furniture===true});
   const ao=await loadRoomAO(asset.name);if(ao){group.userData.aoTextures.push(ao.map);applyRoomAO(model,ao);}
   model.traverse(o=>{if(o.isMesh){o.castShadow=renderer.shadowMap.enabled&&((asset.name==='workstation'&&['dark_phenolic','baked_charcoal_steel','dark_phenolic_worktop','light_powder_coated_steel'].includes(o.material.name))||(asset.name==='wall-cupboard-wcg903560'&&o.material.name==='powdercoat_light_case')||(asset.name==='stool-ch040'&&o.material.name==='black_moulded_pu')||(asset.name==='medik-mk-s06a'&&o.material.name==='satin_stainless_tray')||(asset.name==='metro-1836fs-54ps'&&o.material.name==='brushed_shelf_304')||(asset.name==='kwc-fg12l-2030066009'&&o.material.name==='satin_stainless_bin')||(asset.name==='akromils-39085-blue'&&o.material.name==='blue_polyolefin_tote_body')||(asset.name==='belart-h18962-0006'&&o.material.name==='satin_brushed_stainless_steel'));o.receiveShadow=renderer.shadowMap.enabled;}});
   const positions=asset.positions||[asset.position];
   positions.forEach((p,i)=>{const item=i?model.clone(true):model;if(asset.placementNames)item.name=asset.placementNames[i];item.position.set(...p);item.rotation.y=asset.rotationY;group.add(item)});

  }
  if(!canRun())throw new Error('Room asset loading interrupted');
  // Compile model shader variants against live room lighting before replacing fallbacks.
  if(typeof renderer.compileAsync==='function')await renderer.compileAsync(group,camera,scene);
  if(!canRun())throw new Error('Room asset loading interrupted');
  return {group,targets,names:ROOM_ASSETS.map(a=>a.name)};
 }catch(e){disposeRoomAssets(group);throw e}
}
