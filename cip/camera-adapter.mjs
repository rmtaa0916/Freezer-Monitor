// Host adapter: uses existing camera, OrbitControls and invalidate; never creates a renderer.
export function createCameraAdapter({camera,controls,invalidate,poses}){
 if(!camera||!controls||typeof invalidate!=="function"||!Array.isArray(poses)||poses.length<2)throw new TypeError("Missing host camera contract");
 const valid=p=>p&&[p.position,p.target].every(v=>Array.isArray(v)&&v.length===3&&v.every(Number.isFinite))&&Number.isFinite(p.fov)&&p.fov>0&&p.fov<180;
 if(!poses.every(valid))throw new TypeError("Invalid camera poses");
 const original={position:camera.position.toArray(),target:controls.target.toArray(),fov:camera.fov,enabled:controls.enabled};
 let active=false;
 const mix=(a,b,t)=>a+(b-a)*t;
 function apply(a,b,t){camera.position.set(...a.position.map((v,i)=>mix(v,b.position[i],t)));controls.target.set(...a.target.map((v,i)=>mix(v,b.target[i],t)));camera.fov=mix(a.fov,b.fov,t);camera.updateProjectionMatrix();controls.update();invalidate()}
 return {
 begin(){if(active)return;active=true;controls.enabled=false;apply(poses[0],poses[0],0)},
 frame({index,progress}){if(!active)return;const i=Math.max(0,Math.min(poses.length-2,index));const t=Math.max(0,Math.min(1,progress));apply(poses[i],i===poses.length-2?original:poses[i+1],t*t*t*(t*(t*6-15)+10))},
 finish(){if(!active)return;active=false;try{apply(original,original,0)}finally{controls.enabled=original.enabled}},
 get active(){return active}
 };
}
