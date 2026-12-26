import * as T from 'three';
import {ROOM_AO} from './room-ao-data.mjs';
// The atlas is model-space (the source meshes are material-batched with
// their transforms applied). No surface topology or UV changes.
export async function loadRoomAO(name){
 const a=ROOM_AO[name];if(!a)return null;
 const bytes=Uint8Array.from(atob(a.gzip),c=>c.charCodeAt(0));
 const data=new Uint8Array(await new Response(new Blob([bytes]).stream().pipeThrough(new DecompressionStream('gzip'))).arrayBuffer());
 if(data.length!==a.n*a.n*6*4)throw Error('AO atlas size mismatch');
 const map=new T.DataTexture(data,a.n*3,a.n*2,T.RGBAFormat);map.minFilter=map.magFilter=T.LinearFilter;map.needsUpdate=true;
 return {map,n:a.n,min:new T.Vector3(...a.min),size:new T.Vector3(...a.delta),tolerance:Math.max(.002,a.radius*.10)};
}
export function applyRoomAO(model,atlas){
 if(!atlas)return;const seen=new Set();
 model.traverse(o=>{if(!o.isMesh)return;for(const m of (Array.isArray(o.material)?o.material:[o.material])){
 if(seen.has(m)||m.transparent||!m.isMeshStandardMaterial)continue;seen.add(m);
 const before=m.onBeforeCompile, key=m.customProgramCacheKey.bind(m);
 m.onBeforeCompile=shader=>{
  before.call(m,shader);
  Object.assign(shader.uniforms,{cwAOTex:{value:atlas.map},cwAOMin:{value:atlas.min},cwAOSize:{value:atlas.size},cwAOGrid:{value:atlas.n},cwAOTolerance:{value:atlas.tolerance}});
  shader.vertexShader=shader.vertexShader.replace('#include <common>','#include <common>\nvarying vec3 cwAOPos; varying vec3 cwAONormal;').replace('#include <begin_vertex>','#include <begin_vertex>\ncwAOPos=transformed;cwAONormal=objectNormal;');
  shader.fragmentShader=shader.fragmentShader.replace('#include <common>',`#include <common>
varying vec3 cwAOPos; varying vec3 cwAONormal;
uniform sampler2D cwAOTex;uniform vec3 cwAOMin,cwAOSize;uniform float cwAOGrid,cwAOTolerance;
float cwSurfaceAO(){
 vec3 n=normalize(cwAONormal),an=abs(n),p=clamp((cwAOPos-cwAOMin)/max(cwAOSize,vec3(.00001)),0.,1.);
 float face,dep,span;vec2 uv;
 if(an.x>an.y&&an.x>an.z){face=step(0.,n.x);dep=p.x;span=cwAOSize.x;uv=p.yz;}
 else if(an.y>an.z){face=2.+step(0.,n.y);dep=p.y;span=cwAOSize.y;uv=p.xz;}
 else{face=4.+step(0.,n.z);dep=p.z;span=cwAOSize.z;uv=p.xy;}
 // Guard atlas tile boundaries and reject texels that sampled another surface.
 vec2 q=(vec2(mod(face,3.),floor(face/3.))*cwAOGrid+vec2(.5)+clamp(uv,0.,1.)*(cwAOGrid-1.))/vec2(3.*cwAOGrid,2.*cwAOGrid);
 vec4 tex=texture2D(cwAOTex,q);float bakedDepth=dot(tex.gb,vec2(65280.,255.))/65535.;
 float depthMatch=1.-smoothstep(cwAOTolerance*.45,cwAOTolerance,abs(bakedDepth-dep)*span);
 return mix(1.,tex.r,depthMatch*smoothstep(.8,1.,tex.a));
}`)
  .replace('#include <aomap_fragment>',`#include <aomap_fragment>
float cwAO=cwSurfaceAO();
reflectedLight.indirectDiffuse*=cwAO;
reflectedLight.indirectSpecular*=mix(1.,cwAO,.72);
reflectedLight.directDiffuse*=mix(1.,cwAO,.27);`);
 };
 m.customProgramCacheKey=()=>key()+'-depth-ao-v1';m.needsUpdate=true;
 }});
}
