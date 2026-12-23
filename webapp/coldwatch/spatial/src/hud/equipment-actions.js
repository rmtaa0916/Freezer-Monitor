// Only physical surfaces with an operational destination are actionable.
export const EQUIPMENT_ACTIONS=Object.freeze([
 Object.freeze({id:'display',label:'Temperature history',workspace:'telemetry',meshNames:Object.freeze(['controller face — advisory reading only','recessed controller bezel'])}),
 Object.freeze({id:'camera',label:'View camera',workspace:'inspect',meshNames:Object.freeze(['camera shell','camera base','CAMERA_LENS','lens glass'])})
]);
export function registerEquipmentActions(scene){
 const surfaces=[],anchors=new Map();
 for(const action of EQUIPMENT_ACTIONS){
  for(const name of action.meshNames){
   const object=scene.getObjectByName(name);
   if(!object?.isMesh)throw Error('Missing equipment surface: '+name);
   object.userData.hotspot=action.id;
   if(!anchors.has(action.id))anchors.set(action.id,object);
  }
 }
 scene.traverse(o=>{if(o.isMesh&&o.visible&&!o.material.transparent)surfaces.push(o);});
 return {surfaces,anchors};
}
export function pickEquipmentAction(raycaster,surfaces){
 // A noninteractive surface in front must block a target behind it.
 return raycaster.intersectObjects(surfaces,false)[0]?.object?.userData?.hotspot||null;
}
