import * as T from 'three';
const idle=()=>new Promise(resolve=>{if(typeof requestIdleCallback==='function')requestIdleCallback(()=>resolve(),{timeout:160});else setTimeout(resolve,24)});
export async function prewarmShelf({renderer,scene,camera,group,moving,canRun}){
 const result={ready:false,passes:0,ms:[],queuedMs:[]};if(!renderer||!group||!canRun())return result;
 await idle();if(!canRun())return result;
 group.updateWorldMatrix(true,true);
 const b=new T.Box3().setFromObject(group),center=b.getCenter(new T.Vector3()),warm=camera.clone();warm.aspect=1;warm.near=.02;warm.far=60;warm.position.copy(center).add(new T.Vector3(.22,.60,1.1));warm.lookAt(center);warm.updateProjectionMatrix();warm.updateMatrixWorld(true);
 function withStock(mode,fn){const visible=group.visible;group.visible=true;moving(mode);try{return fn()}finally{moving(false);group.visible=visible}}
 // Compile the actual default-framebuffer shader variants without drawing to the visible canvas.
 if(typeof renderer.compileAsync==='function'){
  try{const job=withStock(false,()=>renderer.compileAsync(scene,warm));await Promise.race([job,new Promise(resolve=>setTimeout(resolve,2200))])}catch{}
 }
 for(const mode of [true,false]){
  await idle();if(!canRun())return result;
  const rt=new T.WebGLRenderTarget(32,32,{depthBuffer:true,stencilBuffer:false}),old=renderer.getRenderTarget(),start=performance.now(),gl=renderer.getContext();let fence=null;
  try{
   // Compile offscreen variants before the first draw. Restore the visible target before awaiting.
   if(typeof renderer.compileAsync==='function'){let job;try{withStock(mode,()=>{renderer.setRenderTarget(rt);job=renderer.compileAsync(scene,warm)})}finally{renderer.setRenderTarget(old)}if(job)await Promise.race([job,new Promise(resolve=>setTimeout(resolve,2200))])}
   if(!canRun())return result;
   const queued=performance.now();withStock(mode,()=>{renderer.setRenderTarget(rt);renderer.render(scene,warm);if(typeof gl.fenceSync==='function'){fence=gl.fenceSync(gl.SYNC_GPU_COMMANDS_COMPLETE,0);gl.flush()}else gl.finish()});renderer.setRenderTarget(old);result.queuedMs.push(Math.round(performance.now()-queued));
   // Do not freeze the UI waiting for the GPU. The offscreen commands complete independently.
   if(fence){const t=performance.now();while(performance.now()-t<2500){const status=gl.clientWaitSync(fence,0,0);if(status===gl.ALREADY_SIGNALED||status===gl.CONDITION_SATISFIED)break;if(status===gl.WAIT_FAILED)break;await new Promise(resolve=>setTimeout(resolve,16))}}
   result.passes++;result.ms.push(Math.round(performance.now()-start));
  }finally{if(fence)gl.deleteSync(fence);renderer.setRenderTarget(old);rt.dispose()}
 }
 result.ready=result.passes===2;return result
}
