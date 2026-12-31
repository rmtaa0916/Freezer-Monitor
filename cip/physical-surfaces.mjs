// Reversible cinematic material variants. Shared procedural textures, no network.
export function createPhysicalSurfaces({THREE,model}){
 const canvas=document.createElement('canvas');canvas.width=canvas.height=128;
 const ctx=canvas.getContext('2d'),pixels=ctx.createImageData(128,128);
 let seed=1234567;
 for(let i=0;i<pixels.data.length;i+=4){seed=(Math.imul(seed,1664525)+1013904223)>>>0;const v=115+(seed>>>27);pixels.data[i]=pixels.data[i+1]=pixels.data[i+2]=v;pixels.data[i+3]=255}
 ctx.putImageData(pixels,0,0);
 const texture=new THREE.CanvasTexture(canvas);texture.wrapS=texture.wrapT=THREE.RepeatWrapping;texture.repeat.set(5,5);
 const variants=new Map(),bindings=[];
 model.traverse(o=>{if(!o.isMesh||!o.material)return;const old=o.material;
 const convert=m=>{if(!m.isMeshStandardMaterial||m.transparent||m.emissiveIntensity>0&&m.emissive?.getHex()!==0)return m;
 if(!variants.has(m)){const v=m.clone();v.roughness=Math.max(.32,Math.min(.78,m.roughness));if(!m.bumpMap&&!m.normalMap){v.bumpMap=texture;v.bumpScale=.0015}if(!m.roughnessMap)v.roughnessMap=texture;v.envMapIntensity=.65;variants.set(m,v)}return variants.get(m)};
 const next=Array.isArray(old)?old.map(convert):convert(old);bindings.push([o,old,next])});
 let active=false,disposed=false;
 return {begin(){if(disposed)return;active=true;for(const [o,,m] of bindings)o.material=m},finish(){if(disposed)return;disposed=true;if(active)for(const [o,m] of bindings)o.material=m;for(const m of variants.values())m.dispose();texture.dispose()},get count(){return variants.size}};
}
