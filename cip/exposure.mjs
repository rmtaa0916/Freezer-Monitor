import {chapters,smooth} from './direction.mjs';
// Reversible exposure cue; operational light colors and shadow settings remain untouched.
export function createExposureCue(renderer){
 const base=renderer.toneMappingExposure;
 if(!Number.isFinite(base))throw new TypeError('Invalid exposure');
 let active=true;
 return {frame({index,progress}){if(!active)return;const a=chapters[index]?.exposure??1,b=chapters[index+1]?.exposure??1;renderer.toneMappingExposure=base*(a+(b-a)*smooth(progress))},finish(){if(active){active=false;renderer.toneMappingExposure=base}}};
}
