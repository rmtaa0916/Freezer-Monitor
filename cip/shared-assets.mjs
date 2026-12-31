// Scene-owned assets: one installation per model, independent of cinematic replay.
import {createPhysicalSurfaces} from './physical-surfaces.mjs';
import {createArchitecturalStage} from './architectural-stage.mjs';
const owners=new WeakMap();
export function installSharedAssets({THREE,scene,renderer,model,GLTFLoader,invalidate}){
 const previous=owners.get(scene);if(previous?.model===model)return previous;
 previous?.finish();
 const bounds=new THREE.Box3().setFromObject(model);
 const surfaces=createPhysicalSurfaces({THREE,model}),architecture=createArchitecturalStage({THREE,scene,renderer,bounds,GLTFLoader,invalidate});
 let closed=false;
 const owner={model,finish(){if(closed)return;closed=true;try{surfaces.finish()}finally{architecture.finish();owners.delete(scene)}},get count(){return architecture.count},get materials(){return surfaces.count}};
 try{surfaces.begin();architecture.begin();owners.set(scene,owner);return owner}catch(error){owner.finish();throw error}
}
