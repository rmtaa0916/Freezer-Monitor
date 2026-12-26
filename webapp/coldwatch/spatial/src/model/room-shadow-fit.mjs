import * as T from 'three';
// Fit once at scene creation and on entry of detailed assets, not per frame.
// Keep the existing light, caster cap, and texture size. This is coverage, not
// a promise of a tighter or higher-resolution shadow frustum.
export function fitRoomShadow(scene,freezer,renderer,quality){
 const key=scene?.children.find(o=>o.isDirectionalLight);
 if(!key||!freezer||!renderer?.shadowMap)return false;
 const objects=[freezer,scene.getObjectByName('Illustrative freezer-facing camera rig'),scene.getObjectByName('Illustrative cold-storage laboratory')].filter(Boolean);
 scene.updateMatrixWorld(true);key.target.updateMatrixWorld(true);key.shadow.updateMatrices(key);
 const c=key.shadow.camera,b=new T.Box3(),p=new T.Vector3();
 for(const o of objects){
  const world=new T.Box3().setFromObject(o);
  if(world.isEmpty())continue;
  for(const x of [world.min.x,world.max.x])for(const y of [world.min.y,world.max.y])for(const z of [world.min.z,world.max.z])b.expandByPoint(p.set(x,y,z).applyMatrix4(c.matrixWorldInverse));
 }
 if(b.isEmpty()||![...b.min.toArray(),...b.max.toArray()].every(Number.isFinite)||b.max.z>=-.1)return false;
 const pad=1.1,near=Math.max(.1,-b.max.z-pad),far=Math.max(1,-b.min.z+pad);
 if(far<=near)return false;
 Object.assign(c,{left:b.min.x-pad,right:b.max.x+pad,bottom:b.min.y-pad,top:b.max.y+pad,near,far});
 c.updateProjectionMatrix();renderer.shadowMap.needsUpdate=!!quality.shadows;return true;
}
