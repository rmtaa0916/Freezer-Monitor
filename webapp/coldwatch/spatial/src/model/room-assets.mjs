import * as T from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { ROOM_ASSETS } from './room-assets-data.js';

const idle=()=>new Promise(resolve=>typeof requestIdleCallback==='function'?requestIdleCallback(resolve,{timeout:140}):setTimeout(resolve,16));
export function disposeRoomAssets(group){
 const geometry=new Set(),materials=new Set();
 group.traverse(o=>{if(o.isMesh){geometry.add(o.geometry);for(const m of Array.isArray(o.material)?o.material:[o.material])materials.add(m)}});
 geometry.forEach(g=>g?.dispose());materials.forEach(m=>m?.dispose());
}
async function parseModel(encoded){
 const bytes=Uint8Array.from(atob(encoded),c=>c.charCodeAt(0));
 const data=await new Response(new Blob([bytes]).stream().pipeThrough(new DecompressionStream('gzip'))).arrayBuffer();
 return (await new GLTFLoader().parseAsync(data,'')).scene;
}
export async function prepareRoomAssets({room,renderer,camera,scene,canRun}){
 const group=new T.Group();group.name='Detailed architectural room assets';
 const replacements=new Set(ROOM_ASSETS.flatMap(a=>a.replace));
 const targets=room.children.filter(o=>replacements.has(o.name));
 if(targets.length!==23||[...replacements].some(n=>!targets.some(o=>o.name===n)))throw new Error('Room fallback geometry changed');
 try{
  for(const asset of ROOM_ASSETS){
   await idle();if(!canRun())throw new Error('Room asset loading interrupted');
   const model=await parseModel(asset.gzip);
   model.name=asset.name;
   const size=new T.Box3().setFromObject(model).getSize(new T.Vector3()).toArray();
   if(size.some((v,i)=>!Number.isFinite(v)||Math.abs(v-asset.size_m[i])>.003)) {disposeRoomAssets(model);throw new Error('Room asset bounds mismatch: '+asset.name)}
   model.traverse(o=>{if(o.isMesh){o.castShadow=false;o.receiveShadow=renderer.shadowMap.enabled;}});
   const positions=asset.positions||[asset.position];
   positions.forEach((p,i)=>{const item=i?model.clone(true):model;item.position.set(...p);item.rotation.y=asset.rotationY;group.add(item)});
  }
  if(!canRun())throw new Error('Room asset loading interrupted');
  // Compile model shader variants against live room lighting before replacing fallbacks.
  if(typeof renderer.compileAsync==='function')await renderer.compileAsync(group,camera,scene);
  if(!canRun())throw new Error('Room asset loading interrupted');
  return {group,targets,names:ROOM_ASSETS.map(a=>a.name)};
 }catch(e){disposeRoomAssets(group);throw e}
}
