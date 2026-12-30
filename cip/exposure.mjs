// Exposure-only cinematic lighting: preserves operational alert colors and shadow configuration.
export function createExposureCue(renderer){
 const base=renderer.toneMappingExposure;
 if(!Number.isFinite(base))throw new TypeError('Invalid exposure');
 let active=true;
 return {frame({index,progress}){if(!active)return;const p=Math.max(0,Math.min(1,progress));const smooth=p*p*(3-2*p);renderer.toneMappingExposure=base*(index===0?.65+.35*smooth:1)},finish(){if(active){active=false;renderer.toneMappingExposure=base}}};
}
