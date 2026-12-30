// R15: shared cinematic direction. No additional WebGL passes or dependencies.
export const clamp=(v)=>Math.max(0,Math.min(1,v));
export const smooth=v=>{v=clamp(v);return v*v*(3-2*v)};
export function cubic(a,b,c,d,t){
 t=clamp(t);const u=1-t;
 return u*u*u*a+3*u*u*t*b+3*u*t*t*c+t*t*t*d;
}
export function cameraCoordinate(a,b,t,bow=0){
 return cubic(a,a+(b-a)*.25+bow,b-(b-a)*.25+bow,b,t);
}
export const chapters=[
 {label:'01 / THE ENVIRONMENT',subtitle:'A dedicated environment for cryogenic preservation.',accent:'#a7e5f5',shot:'ESTABLISHING VIEW',exposure:.88},
 {label:'02 / THE RESEARCH',subtitle:'Research continuity, protected at the source.',accent:'#d3e8f0',shot:'PRESERVATION DETAIL',exposure:1.03},
 {label:'03 / THE SYSTEM',subtitle:'From spatial context to operational awareness.',accent:'#9fe6cd',shot:'OPERATIONAL HANDOVER',exposure:.98}
];
export function visualCue(index,progress,elapsed,total){
 const p=clamp(progress),enter=smooth(p/.18),exit=smooth((1-p)/.15);
 return {reveal:enter*exit,progress:clamp(elapsed/total),veil:index===0?.6*(1-enter):index===chapters.length-1?.28*(1-exit):0};
}
export function createFrameBudget(){
 let previous=null,slow=0,fast=0,level='full';
 return {sample(now){if(previous!==null){const dt=now-previous;if(dt>25){slow++;fast=0}else{fast++;slow=Math.max(0,slow-1)}if(slow>=8)level='compact';if(fast>=90)level='full'}previous=now;return level},get level(){return level}};
}
