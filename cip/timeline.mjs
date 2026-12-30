// CIP R03: dependency-free host-owned timeline.
export function createCIP({scenes,onFrame=()=>{},onEnter=()=>{},onError=()=>{},reducedMotion=false,urgent=false}){
 if(!Array.isArray(scenes)||!scenes.length||scenes.some(s=>!Number.isFinite(s.duration)||s.duration<=0)) throw new TypeError("Invalid scenes");
 const total=scenes.reduce((n,s)=>n+s.duration,0);
 let state="idle",elapsed=0,last=null,raf=0,ready=false;
 function fail(e){cancelAnimationFrame(raf);state="failed";try{onError(e)}finally{onEnter({reason:"error",ready})}}
 function enter(reason="skip"){if(["entered","failed","disposed"].includes(state))return;cancelAnimationFrame(raf);state="entered";onEnter({reason,ready})}
 function render(){let t=elapsed;let i=0;while(i<scenes.length-1&&t>=scenes[i].duration){t-=scenes[i++].duration}onFrame({scene:scenes[i],index:i,progress:Math.min(1,t/scenes[i].duration),elapsed,total,ready,state})}
 function tick(now){if(state!=="running")return;try{if(last!==null)elapsed=Math.min(total,elapsed+Math.max(0,now-last));last=now;render();if(state!=="running")return;if(elapsed>=total){if(ready)enter("complete");else state="waiting"}else raf=requestAnimationFrame(tick)}catch(e){fail(e)}}
 return {
 start(){if(state!=="idle")return;if(urgent||reducedMotion){enter(urgent?"urgent":"reduced-motion");return}state="running";raf=requestAnimationFrame(tick)},
 skip(){enter("skip")},
 pause(){if(state==="running"){cancelAnimationFrame(raf);state="paused";last=null}},
 resume(){if(state==="paused"){state="running";raf=requestAnimationFrame(tick)}},
 setReady(value=true){ready=Boolean(value);if(ready&&state==="waiting")enter("complete")},
 dispose(){cancelAnimationFrame(raf);state="disposed"},
 get state(){return state}
 };
}
