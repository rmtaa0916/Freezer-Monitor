import {createNarrative} from './narrative.mjs';
import {createSpatialGraphics} from './spatial-graphics.mjs';
import {createExposureCue} from './exposure.mjs';
import {createSoundtrack,soundtrackCredit} from './soundtrack.mjs';
import {createCIP} from './timeline.mjs';
import {createCameraAdapter} from './camera-adapter.mjs';
import {scenes,chapters,storyboard} from './immersion-direction.mjs';
import {createImmersionViewport} from './immersion-viewport.mjs';
import {createImmersionLighting} from './immersion-lighting.mjs';
import {visualCue,createFrameBudget} from './direction.mjs';

export function mountEntry({root,camera,controls,renderer,invalidate,eligible,lights=[],bounds=null,model=null,THREE=null,scene=null,onExit=()=>{}}){
 if(!eligible()||matchMedia('(prefers-reduced-motion: reduce)').matches)return null;
 const ambient=createSoundtrack(globalThis.__COLDWATCH_CIP_SOUNDTRACK_URL__);
 const exposure=createExposureCue(renderer);
 const adapter=createCameraAdapter({camera,controls,invalidate,poses:storyboard(bounds)});
 const budget=createFrameBudget();
 const viewport=createImmersionViewport(root);
 const rig=createImmersionLighting({THREE,scene,bounds,lights});
 let graphics=null;let narrative=null;let flow=null;
 const make=(tag,cls,content='')=>{const e=document.createElement(tag);e.className=cls;e.textContent=content;return e};
 const overlay=make('section','cip15');
 flow=make('div','cip21-flow');flow.hidden=true;const imageTile=make("canvas","cip21-image");imageTile.width=240;imageTile.height=100;const flowLabel=make("div","cip21-flow-label");flow.append(imageTile,flowLabel);overlay.append(flow);
 overlay.setAttribute('aria-label','Coldwatch introduction');
 const style=make('style','',`
 .cip15{position:absolute;inset:0;z-index:20;overflow:hidden;pointer-events:none;color:#f3f8fc;--accent:#a7e5f5;font-family:system-ui,sans-serif;isolation:isolate}
 .cip15 *{box-sizing:border-box}
 .cip21-flow{position:absolute;right:4%;top:12%;padding:14px 20px;border-left:3px solid #7de5ff;background:#06121de8;color:#c5f4ff;font:600 14px system-ui;letter-spacing:.08em;z-index:3}.cip21-flow[hidden]{display:none}.cip21-image{display:block;width:min(240px,32vw);height:auto;margin-bottom:10px}.cip21-flow-label{font-size:11px}
 .cip15-shade,.cip15-veil{position:absolute;inset:0;pointer-events:none}
 .cip15-shade{background:linear-gradient(0deg,#050f18f5 0%,#050f1899 25%,transparent 66%),linear-gradient(90deg,#050f1844,transparent 75%)}
 .cip15-atmosphere{position:absolute;inset:0;pointer-events:none;background:radial-gradient(ellipse at 70% 22%,#8acde214,transparent 55%),radial-gradient(ellipse at 50% 50%,transparent 48%,#02091055 100%);opacity:.8}
 .cip15[data-budget=compact] .cip15-atmosphere{display:none}
 .cip15-veil{background:#07121c;opacity:0}
 .cip15-top{position:absolute;inset:clamp(12px,3vw,32px) clamp(16px,4vw,48px) auto;display:flex;justify-content:space-between;align-items:center;gap:12px;font-size:10px;letter-spacing:.17em}
 .cip15-brand{display:flex;align-items:center;gap:9px;font-weight:700}
 .cip15-mark{width:24px;height:24px;border:1px solid var(--accent);border-radius:50%;display:grid;place-items:center;color:var(--accent);font-size:14px}
 .cip15-shot{color:var(--accent);text-align:right}
 .cip15-copy{position:absolute;left:clamp(16px,4vw,48px);right:clamp(16px,4vw,48px);bottom:clamp(16px,4vw,42px);display:flex;flex-direction:column;align-items:flex-start}
 .cip15-chapter{color:var(--accent);font-size:10px;font-weight:700;letter-spacing:.19em;margin-bottom:8px}
 .cip15 h2{color:inherit;font:600 clamp(26px,5.5vw,76px)/1.02 system-ui;letter-spacing:-.055em;max-width:18ch;text-wrap:balance;margin:0 0 8px}
 .cip15 p{color:#d5e5ed;font:400 clamp(12px,1.6vw,17px)/1.45 system-ui;max-width:48ch;margin:0}
 .cip15-rail{display:flex;gap:5px;width:min(300px,75%);margin:16px 0 12px}
 .cip15-segment{height:2px;background:#ffffff30;flex:1;overflow:hidden}
 .cip15-segment i{display:block;width:100%;height:100%;background:var(--accent);transform:scaleX(0);transform-origin:left}
 .cip15-actions{display:flex;gap:8px;flex-wrap:wrap}
 .cip15 button{pointer-events:auto;min-height:44px;padding:8px 14px;border:1px solid #78909c;border-radius:5px;background:#10232ee8;color:white;font:500 12px system-ui}
 .cip15 button:focus-visible{outline:2px solid var(--accent);outline-offset:3px}
 .cip15-credit{color:#c4d2dc;font-size:10px;margin-top:8px;max-width:65ch}
 .cip15[data-budget=compact] .cip15-veil{display:none}
 @media(max-height:420px){.cip15-top{inset:8px 16px auto}.cip15-copy{bottom:8px}.cip15 h2{font-size:clamp(20px,4vw,36px)}.cip15-rail{margin:7px 0}.cip15-credit{font-size:9px}.cip15 button{min-height:36px}}
 `);
 const shade=make('div','cip15-shade'),veil=make('div','cip15-veil');
 const top=make('div','cip15-top'),brand=make('div','cip15-brand'),shot=make('span','cip15-shot');
 brand.append(make('span','cip15-mark','✳'),make('span','','COLDWATCH / SPATIAL'));
 top.append(brand,shot);
 const copy=make('div','cip15-copy'),chapter=make('small','cip15-chapter'),title=make('h2',''),subtitle=make('p','');
 const rail=make('div','cip15-rail'),bars=scenes.map(()=>{const s=make('div','cip15-segment'),b=make('i','');s.append(b);rail.append(s);return b});
 const actions=make('div','cip15-actions'),sound=make('button','','Soundtrack on by default'),skip=make('button','','Skip introduction');
 sound.type=skip.type='button';actions.append(sound,skip);
 copy.append(chapter,title,subtitle,rail,actions,make('small','cip15-credit',soundtrackCredit));
 overlay.append(style,make('div','cip15-atmosphere'),shade,veil,top,copy);
 let closed=false,busy=false,enabled=false,muted=false,exitReason=null,lastIndex=-1,lastLevel='',lastProgress=-1;
 function setChapter(index){
  const meta=chapters[index];chapter.textContent=meta.label;title.textContent=scenes[index].title;subtitle.textContent=meta.subtitle;shot.textContent=meta.shot;overlay.style.setProperty('--accent',meta.accent);
 }
 setChapter(0);
 async function startSound(){if(busy||closed)return;busy=true;try{enabled=await ambient.start();if(!closed)sound.textContent=enabled?'Mute sound':globalThis.__COLDWATCH_CIP_SOUNDTRACK_URL__?'Tap to enable sound':'Soundtrack unavailable'}finally{busy=false}}
 sound.onclick=()=>{if(busy||closed)return;if(!enabled){void startSound();return}muted=!muted;ambient.mute(muted);sound.textContent=muted?'Unmute sound':'Mute sound'};
 function cleanup(reason){if(closed)return;closed=true;ambient.stop(reason!=='complete');try{viewport.finish();graphics?.finish();narrative?.finish();rig.finish();exposure.finish()}finally{try{adapter.finish()}finally{overlay.remove();document.removeEventListener('visibilitychange',visibility);onExit(exitReason??reason)}}}
 const timeline=createCIP({scenes,onFrame:f=>{
  if(!eligible()){exitReason='eligibility';timeline.skip();return}
  rig.frame(f);narrative?.frame(f.index,f.progress);if(flow){flow.hidden=f.index!==3;flowLabel.textContent=f.progress<.33?"01 / IMAGE ACQUISITION":f.progress<.66?"02 / OCR INTERPRETATION": "03 / ADVISORY READING";if(!flow.hidden){const ctx=imageTile.getContext("2d"),t=f.progress;ctx.fillStyle="#081b29";ctx.fillRect(0,0,240,100);const face=model?.getObjectByName("controller face — advisory reading only");const source=face?.material?.map?.image;if(t<.55&&source){try{ctx.drawImage(source,0,0,240,100)}catch{}}ctx.strokeStyle="#8eeaff";ctx.lineWidth=2;ctx.strokeRect(8,8,224,84);if(t<.66){ctx.fillStyle="#80eaff66";ctx.fillRect(8,8+84*((t*4)%1),224,3)}else{ctx.fillStyle="#bdefff";ctx.font="16px system-ui";ctx.fillText("ADVISORY ONLY",24,43);ctx.font="12px system-ui";ctx.fillText("Illustrative processing",24,67)}}}adapter.frame(f);if(f.index===4&&f.progress>.8)viewport.finish();graphics?.frame(f,overlay.dataset.budget);
  if(lastIndex!==f.index){overlay.dataset.shot=String(f.index);setChapter(f.index);lastIndex=f.index;lastProgress=-1}
  const cue=visualCue(Math.min(f.index,2),f.progress,f.elapsed,f.total),level=budget.sample(performance.now());
  if(level!==lastLevel){overlay.dataset.budget=level;lastLevel=level}
  const q=Math.round(f.progress*240)/240;
  if(q!==lastProgress){
   lastProgress=q;title.style.opacity=subtitle.style.opacity=String(.15+.85*cue.reveal);
   title.style.transform='translateY('+8*(1-cue.reveal)+'px)';
   veil.style.opacity=String(cue.veil);
   for(let i=0;i<bars.length;i++)bars[i].style.transform='scaleX('+(i<f.index?1:i===f.index?q:0)+')';
  }
 },onEnter:({reason})=>cleanup(reason)});
 function visibility(){if(document.hidden){exitReason='visibility-hidden';timeline.skip()}}
 skip.onclick=()=>{exitReason='user-skip';timeline.skip()};
 try{root.append(overlay);viewport.begin(overlay);rig.begin();narrative=createNarrative({THREE,scene,bounds,model});document.addEventListener('visibilitychange',visibility);graphics=THREE&&bounds?createSpatialGraphics({THREE,camera,bounds,root:overlay}):null;adapter.begin();timeline.setReady(true);timeline.start();void startSound()}catch(e){timeline.dispose();cleanup('error');throw e}
 return {interrupt:(reason='host-interrupt')=>{exitReason=reason;timeline.skip()},get active(){return !closed}};
}
