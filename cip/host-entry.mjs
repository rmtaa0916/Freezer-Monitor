import {createCIP} from './timeline.mjs';
import {createCameraAdapter} from './camera-adapter.mjs';
import {scenes,poses} from './coldwatch-scenes.mjs';
// Host must call interrupt before navigation, resize, context loss or 2D switch.
export function mountEntry({root,camera,controls,invalidate,eligible,onExit=()=>{}}){
 if(!eligible()||matchMedia('(prefers-reduced-motion: reduce)').matches)return null;
 const adapter=createCameraAdapter({camera,controls,invalidate,poses});
 const overlay=document.createElement('section');
 overlay.setAttribute('aria-label','Coldwatch introduction');
 overlay.style.cssText='position:absolute;inset:0;z-index:20;pointer-events:none;display:flex;flex-direction:column;justify-content:flex-end;padding:clamp(16px,5vw,56px);background:linear-gradient(transparent 35%,rgba(5,15,24,.92));color:white';
 const title=document.createElement('h2');title.textContent='Coldwatch';
 const button=document.createElement('button');button.type='button';button.textContent='Skip introduction';button.style.cssText='pointer-events:auto;align-self:flex-start;padding:12px 20px';
 overlay.append(title,button);
 let closed=false;
 function cleanup(reason){if(closed)return;closed=true;try{adapter.finish()}finally{overlay.remove();document.removeEventListener('visibilitychange',visibility);onExit(reason)}}
 const timeline=createCIP({scenes,onFrame:f=>{if(!eligible()){timeline.skip();return}adapter.frame(f);title.textContent=f.scene.title},onEnter:({reason})=>cleanup(reason)});
 function visibility(){if(document.hidden)timeline.pause();else timeline.resume()}
 button.onclick=()=>timeline.skip();
 try{root.append(overlay);document.addEventListener('visibilitychange',visibility);adapter.begin();timeline.setReady(true);timeline.start()}catch(e){timeline.dispose();cleanup('error');throw e}
 return {interrupt:()=>timeline.skip(),get active(){return !closed}};
}
