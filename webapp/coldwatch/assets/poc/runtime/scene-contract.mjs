// Semantic scene contract, independent of rendering and private data.
export const sceneContract=Object.freeze({
  equipment:['FREEZER_ROOT','FREEZER_DISPLAY','FREEZER_DOOR','FREEZER_HANDLE','FREEZER_GRILLE'],
  observation:['CAMERA_ROOT','CAMERA_LENS','OBSERVATION_TARGET'],
  environment:['ROOM_ROOT','FLOOR','WALL_BACK'],
  workspaces:['overview','inspection','observation','analytics','incidents','diagnostics']
});
export function validateScene(scene,contract=sceneContract){
  const missing=[];
  for(const group of ['equipment','observation','environment'])for(const name of contract[group])if(!scene.getObjectByName(name))missing.push(name);
  return {ok:missing.length===0,missing};
}
export function observationState({value,visibility,current,threshold}={}){
  const usable=current===true&&visibility==='AVAILABLE_ADVISORY'&&Number.isInteger(value)&&value>=0&&value<=99;
  const validThreshold=Number.isInteger(threshold)&&threshold>=0&&threshold<=99;
  return Object.freeze({digits:usable?String(value).padStart(2,'0'):'—',tone:!usable||!validThreshold?'unknown':value<=threshold?'alert':'normal',source:'camera-observation',door:'unknown',compressor:'unknown',power:'unknown',internalTemperature:'unknown'});
}
