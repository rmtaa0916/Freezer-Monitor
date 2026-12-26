import * as T from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { mergeGeometries } from 'three/addons/utils/BufferGeometryUtils.js';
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
// Ceiling is a cutaway surface, visible only from inside. The two documented
// 1195 x 595 mm troffers are surrounded by exact apertures at the provisional positions.
function ceilingAroundFixtures(positions,size){
 const group=new T.Group();group.name='Illustrative cutaway ceiling, recessed lighting';
 const bottom=positions[0][1]-size[1]/2,z0=positions[0][2]-size[2]/2,z1=positions[0][2]+size[2]/2;
 const material=new T.MeshStandardMaterial({color:'#e8e9e4',roughness:.87,metalness:0,side:T.FrontSide});
 const tile=(x0,x1,a,b)=>{if(x1<=x0||b<=a)return;const m=new T.Mesh(new T.PlaneGeometry(x1-x0,b-a),material);m.rotation.x=Math.PI/2;m.position.set((x0+x1)/2,bottom,(a+b)/2);m.receiveShadow=false;group.add(m)};
 tile(-3.5,3.5,-1.45,z0);tile(-3.5,3.5,z1,2.35);
 let x=-3.5;
 for(const pos of [...positions].sort((l,r)=>l[0]-r[0])){const start=pos[0]-size[0]/2,end=pos[0]+size[0]/2;tile(x,start,z0,z1);x=end}
 tile(x,3.5,z0,z1);return group;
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
   if(asset.name==='linear-light')group.add(ceilingAroundFixtures(positions,asset.size_m));
  }
  if(!canRun())throw new Error('Room asset loading interrupted');
  // Compile model shader variants against live room lighting before replacing fallbacks.
  if(typeof renderer.compileAsync==='function')await renderer.compileAsync(group,camera,scene);
  if(!canRun())throw new Error('Room asset loading interrupted');
  return {group,targets,names:ROOM_ASSETS.map(a=>a.name)};
 }catch(e){disposeRoomAssets(group);throw e}
}
