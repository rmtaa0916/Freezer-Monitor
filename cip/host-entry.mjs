import {createExposureCue} from './exposure.mjs';
import {createSoundtrack,soundtrackCredit} from './soundtrack.mjs';
import {createCIP} from './timeline.mjs';
import {createCameraAdapter} from './camera-adapter.mjs';
import {scenes,poses} from './coldwatch-scenes.mjs';
// Host must call interrupt before navigation, resize, context loss or 2D switch.
export function mountEntry({root,camera,controls,renderer,invalidate,eligible,onExit=()=>{}}){
 if(!eligible()||matchMedia('(prefers-reduced-motion: reduce)').matches)return null;
 const ambient=createSoundtrack(globalThis.__COLDWATCH_CIP_SOUNDTRACK_URL__);
 const exposure=createExposureCue(renderer);
 const adapter=createCameraAdapter({camera,controls,invalidate,poses});
 const overlay=document.createElement('section');
 overlay.setAttribute('aria-label','Coldwatch introduction');
 overlay.style.cssText='position:absolute;inset:0;z-index:20;pointer-events:none;display:flex;flex-direction:column;justify-content:flex-end;padding:clamp(16px,5vw,56px);background:linear-gradient(0deg,rgba(5,15,24,.96),rgba(5,15,24,.42) 32%,transparent 65%),linear-gradient(90deg,rgba(5,15,24,.25),transparent 60%);color:white';
 const title=document.createElement('h2');title.textContent='Coldwatch';
 const button=document.createElement('button');button.type='button';button.textContent='Skip introduction';button.style.cssText='pointer-events:auto;align-self:flex-start;padding:12px 20px';
 title.style.cssText='font:600 clamp(28px,6vw,76px)/1.05 system-ui;letter-spacing:-.055em;max-width:18ch;text-wrap:balance;margin:0 0 16px;text-shadow:0 2px 24px #000';
 const kicker=document.createElement('small');kicker.textContent='COLDWATCH  /  CRYOSTORAGE INTELLIGENCE';kicker.style.cssText='letter-spacing:.18em;color:#b9e2ef;margin-bottom:12px';
 const sound=document.createElement('button');sound.type='button';sound.textContent='Soundtrack on by default';sound.style.cssText=button.style.cssText;
 let enabled=false,busy=false;
 async function startSound(){if(busy||closed)return;busy=true;try{enabled=await ambient.start();if(!closed)sound.textContent=enabled?'Mute sound':globalThis.__COLDWATCH_CIP_SOUNDTRACK_URL__?'Tap to enable sound':'Soundtrack unavailable';}finally{busy=false}}
 sound.onclick=async()=>{if(busy||closed)return;busy=true;try{if(!enabled){enabled=await ambient.start();if(!closed)sound.textContent=enabled?'Mute sound':'Sound unavailable';}else{const muted=sound.textContent==='Mute sound';ambient.mute(muted);sound.textContent=muted?'Unmute sound':'Mute sound';}}finally{busy=false}};
 const credit=document.createElement('small');credit.textContent=soundtrackCredit;credit.style.cssText='color:#d0dce5;font-size:11px;margin-top:8px';const actions=document.createElement('div');actions.style.cssText='display:flex;flex-wrap:wrap;gap:8px';
 for(const b of [sound,button])b.style.cssText='pointer-events:auto;min-height:44px;padding:8px 16px;border:1px solid #78909c;border-radius:6px;background:#10232ee8;color:#fff;font:500 13px system-ui';
 actions.append(sound,button);
 const track=document.createElement('div');track.style.cssText='height:2px;background:#ffffff30;width:min(240px,70%);margin:12px 0';
 const bar=document.createElement('div');bar.style.cssText='height:100%;width:100%;background:#b9e2ef;transform:scaleX(0);transform-origin:left';track.append(bar);
 overlay.append(kicker,title,track,actions,credit);
 let closed=false,exitReason=null,lastTitle='',lastReveal=-1;
 function cleanup(reason){if(closed)return;closed=true;void ambient.stop();try{exposure.finish();adapter.finish()}finally{overlay.remove();document.removeEventListener('visibilitychange',visibility);onExit(exitReason??reason)}}
 const timeline=createCIP({scenes,onFrame:f=>{if(!eligible()){exitReason='eligibility';timeline.skip();return}exposure.frame(f);adapter.frame(f);if(lastTitle!==f.scene.title){lastTitle=f.scene.title;title.textContent=lastTitle;lastReveal=-1}const reveal=Math.min(1,f.progress*5);const eased=reveal*reveal*(3-2*reveal);if(lastReveal!==eased){lastReveal=eased;title.style.opacity=String(.2+.8*eased);title.style.transform='translateY('+12*(1-eased)+'px)';}bar.style.transform='scaleX('+Math.min(1,f.elapsed/f.total)+')'},onEnter:({reason})=>cleanup(reason)});
 function visibility(){if(document.hidden){exitReason='visibility-hidden';timeline.skip();}else timeline.resume()}
 button.onclick=()=>{exitReason='user-skip';timeline.skip()};
 try{root.append(overlay);document.addEventListener('visibilitychange',visibility);adapter.begin();timeline.setReady(true);timeline.start();void startSound()}catch(e){timeline.dispose();cleanup('error');throw e}
 return {interrupt:(reason='host-interrupt')=>{exitReason=reason;timeline.skip()},get active(){return !closed}};
}
