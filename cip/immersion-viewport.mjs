// Own only presentation layout; monitoring continues without DOM removal.
export function createImmersionViewport(stage){
 const saved=[],style=document.createElement('style');
 const canvas=stage.querySelector('canvas');
 if(!canvas)throw new Error('Cinematic canvas unavailable');
 const hide=node=>{saved.push([node,node.style.getPropertyValue('visibility'),node.style.getPropertyPriority('visibility'),node.inert]);node.style.setProperty('visibility','hidden','important');node.inert=true};
 let active=false;
 return {begin(overlay){if(active)return;active=true;
  // Hide siblings along the canvas and overlay ancestry, preserving layout and renderer dimensions.
  const keep=new Set([canvas,overlay]);for(const leaf of [canvas,overlay])for(let n=leaf;n;n=n.parentElement)keep.add(n);
  for(const n of keep){if(n===canvas||n===overlay||!n.children)continue;for(const child of n.children)if(!keep.has(child)&&!['SCRIPT','STYLE','LINK'].includes(child.tagName))hide(child)}
  style.textContent='.cip15{z-index:2147483000!important}.cip15-shade{background:linear-gradient(90deg,#06121de8, #06121d44 45%,transparent 70%),linear-gradient(0deg,#06121ddd,transparent 32%)!important}.cip15-copy{bottom:clamp(28px,8vh,90px)!important;max-width:46%;right:auto!important}.cip15 h2{font-size:clamp(24px,4.4vw,64px)!important}.cip15-top{top:24px!important}.cip15-credit{max-width:38ch!important}@media(max-width:650px){.cip15-copy{max-width:85%;bottom:18px!important}}';
  style.textContent+=' .cip15[data-shot="2"] .cip15-copy{max-width:32%;bottom:24px!important}.cip15[data-shot="2"] h2{font-size:clamp(20px,2.7vw,42px)!important}.cip15[data-shot="3"] h2{font-size:clamp(22px,3.1vw,48px)!important}';document.head.append(style);
 },finish(){if(!active)return;active=false;style.remove();for(const [n,v,p,i] of saved.reverse()){if(v)n.style.setProperty('visibility',v,p);else n.style.removeProperty('visibility');n.inert=i}saved.length=0}};
}
