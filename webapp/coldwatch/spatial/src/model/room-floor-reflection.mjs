// Site photo shows a polished floor reflecting overhead light; not a measured
// BRDF, irradiance or surveyed fixture placement. Use the existing modeled
// 1163 x 551 mm CRG24 lens and illustrative room positions. Analytic, at most
// two rectangles, no reflection render target, light, texture or draw call.
import * as T from 'three';
import {MANUFACTURER_LAYOUT} from './room-layout.mjs';
const fixture=MANUFACTURER_LAYOUT['linear-light'];
export const FLOOR_REFLECTION=Object.freeze({
  lightY:fixture.positions[0][1]-.0543,
  centers:Object.freeze(fixture.positions.map(p=>Object.freeze([p[0],p[2]]))),
  halfSize:Object.freeze([.5815,.2755]),edgeInside:.035,edgeOutside:.12,
  baseGain:.24,grazingGain:.16,maxTravel:40,
});
const f=FLOOR_REFLECTION;
const fmt=x=>Number(x).toFixed(5);
const vec2=a=>'vec2('+a.map(fmt).join(',')+')';
const glsl=`
varying vec3 cwFloorWorld;
uniform float cwFloorReflectEnabled;
uniform vec3 cwFloorBox0Min, cwFloorBox0Max, cwFloorBox1Min, cwFloorBox1Max;
float cwFloorRect(vec2 p, vec2 center){
  vec2 d=abs(p-center)-${vec2(f.halfSize)};
  return 1.-smoothstep(-${fmt(f.edgeInside)},${fmt(f.edgeOutside)},max(d.x,d.y));
}
bool cwFloorBlocked(vec3 p,vec3 direction,float travel,vec3 lo,vec3 hi){
  vec3 inv=mix(vec3(-1.),vec3(1.),step(vec3(0.),direction))/max(abs(direction),vec3(.0001));
  vec3 a=(lo-p)*inv,b=(hi-p)*inv;
  vec3 lower=min(a,b),upper=max(a,b);
  float enter=max(max(lower.x,lower.y),lower.z);
  float leave=min(min(upper.x,upper.y),upper.z);
  return leave>=max(enter,.015)&&enter<travel-.02;
}
float cwFloorFixtureReflection(){
  if(cwFloorReflectEnabled<.5)return 0.;
  vec3 v=normalize(cameraPosition-cwFloorWorld);
  if(v.y<.025)return 0.;
  vec3 r=reflect(-v,vec3(0.,1.,0.));
  float travel=(${fmt(f.lightY)}-cwFloorWorld.y)/r.y;
  if(travel<=.015||travel>${fmt(f.maxTravel)})return 0.;
  vec2 hit=(cwFloorWorld+r*travel).xz;
  float weight=max(cwFloorRect(hit,${vec2(f.centers[0])}),cwFloorRect(hit,${vec2(f.centers[1])}));
  if(weight<.001)return 0.;
  if(cwFloorBlocked(cwFloorWorld,r,travel,cwFloorBox0Min,cwFloorBox0Max)||
     cwFloorBlocked(cwFloorWorld,r,travel,cwFloorBox1Min,cwFloorBox1Max))return 0.;
  return weight*(${fmt(f.baseGain)}+${fmt(f.grazingGain)}*pow(1.-clamp(v.y,0.,1.),3.));
}
`;
export function equipFloorReflection(material){
  const uniforms={
    cwFloorReflectEnabled:{value:0},
    cwFloorBox0Min:{value:new T.Vector3()},cwFloorBox0Max:{value:new T.Vector3()},
    cwFloorBox1Min:{value:new T.Vector3()},cwFloorBox1Max:{value:new T.Vector3()},
  };
  material.userData.floorReflection=uniforms;
  material.onBeforeCompile=shader=>{
    Object.assign(shader.uniforms,uniforms);
    shader.vertexShader=shader.vertexShader
      .replace('#include <common>','#include <common>\nvarying vec3 cwFloorWorld;')
      .replace('#include <begin_vertex>','#include <begin_vertex>\ncwFloorWorld=(modelMatrix*vec4(transformed,1.)).xyz;');
    shader.fragmentShader=shader.fragmentShader
      .replace('#include <common>','#include <common>\n'+glsl)
      .replace('#include <opaque_fragment>','outgoingLight+=vec3(.98,1.,.96)*cwFloorFixtureReflection();\n#include <opaque_fragment>');
  };
  material.customProgramCacheKey=()=> 'coldwatch-floor-fixture-reflection-v1';
  return material;
}
// Called only when the actual detailed fixtures and workstation have committed.
// Use closed-scene box bounds as a conservative obstruction approximation.
export function setFloorReflectionBounds(material,boxes){
  const u=material?.userData?.floorReflection;if(!u)return false;
  u.cwFloorReflectEnabled.value=0;
  if(!Array.isArray(boxes)||boxes.length!==2||boxes.some(b=>!b?.min||!b?.max||b.isEmpty()||
      ![...b.min.toArray(),...b.max.toArray()].every(Number.isFinite)))return false;
  for(let i=0;i<2;i++){
    u['cwFloorBox'+i+'Min'].value.copy(boxes[i].min);
    u['cwFloorBox'+i+'Max'].value.copy(boxes[i].max);
  }
  u.cwFloorReflectEnabled.value=1;return true;
}
// Same geometric computation for bounded non-rendering checks.
export function sampleFloorReflection(point,eye,boxes=[]){
  const v=new T.Vector3().subVectors(eye,point).normalize();
  if(v.y<.025)return 0;
  const r=new T.Vector3(-v.x,v.y,-v.z),distance=(f.lightY-point.y)/r.y;
  if(distance<=.015||distance>f.maxTravel)return 0;
  const hit=point.clone().addScaledVector(r,distance);
  const smooth=(a,b,x)=>{const t=T.MathUtils.clamp((x-a)/(b-a),0,1);return t*t*(3-2*t)};
  const weight=Math.max(...f.centers.map(c=>1-smooth(-f.edgeInside,f.edgeOutside,Math.max(Math.abs(hit.x-c[0])-f.halfSize[0],Math.abs(hit.z-c[1])-f.halfSize[1]))));
  if(weight<.001)return 0;
  for(const box of boxes){
    const intersect=new T.Ray(point,r).intersectBox(box,new T.Vector3());
    if(intersect&&intersect.distanceTo(point)<distance-.02)return 0;
  }
  return weight*(f.baseGain+f.grazingGain*Math.pow(1-T.MathUtils.clamp(v.y,0,1),3));
}
