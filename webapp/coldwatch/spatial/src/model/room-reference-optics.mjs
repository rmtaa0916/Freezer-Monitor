/* Sculta geometry remains untouched. Inspection-only optical calibration based on labware-3d-viewer-v28/orbit.mjs, 38fa5b2. Procedural finish is an approximation of observed textured baked coating; not a scanned texture. */
import * as THREE from 'three';
import {createFurnitureMetalEnvironment,FURNITURE_ENV} from './room-metal-environment.mjs';
export function createOptics({roomMode=false}={}){
 const n=256, data=new Uint8Array(n*n*4);let seed=51731;
 for(let i=0;i<n*n;i++){seed=(Math.imul(seed,1664525)+1013904223)>>>0;const g=Math.round(72+112*(seed/4294967295));data.set([g,g,g,255],i*4)}
 const grain=new THREE.DataTexture(data,n,n,THREE.RGBAFormat);grain.wrapS=grain.wrapT=THREE.RepeatWrapping;grain.magFilter=THREE.LinearFilter;grain.minFilter=THREE.LinearMipmapLinearFilter;grain.generateMipmaps=true;grain.needsUpdate=true;
 let furnitureEnv=null;
 const env=()=>furnitureEnv??(furnitureEnv=createFurnitureMetalEnvironment());
 const finish=(m,furniture)=>{
  if(furniture&&m.name==='tempered_glass_5mm'&&m.isMeshPhysicalMaterial){m.opacity=roomMode?.22:1;m.transparent=roomMode;m.transmission=roomMode?0:.90;m.roughness=.10;m.thickness=.005;m.ior=1.5;m.depthWrite=!roomMode;m.envMap=env();m.envMapIntensity=FURNITURE_ENV.glassIntensity;m.needsUpdate=true;return;}
  if(furniture&&m.metalness>=.4){m.envMap=env();m.envMapIntensity=FURNITURE_ENV.metalIntensity;m.needsUpdate=true;}
  if(m.name==='clear_float_glass_4mm'&&m.isMeshPhysicalMaterial){m.opacity=roomMode?.28:1;m.transparent=roomMode;m.transmission=roomMode?0:.96;m.roughness=.04;m.thickness=.004;m.ior=1.5;m.depthWrite=!roomMode;return;}
  if(m.name==='prismatic_acrylic_smooth_face'&&m.isMeshPhysicalMaterial){m.opacity=roomMode?.84:1;m.transparent=roomMode;m.transmission=roomMode?0:.20;m.roughness=.25;m.thickness=.003175;m.ior=1.49;m.depthWrite=!roomMode;return;}
  if(m.name==='fluorescent_white_glass'){m.emissiveIntensity=0;return;}
  const copper=m.name==='copper_orange_baked_coating',phenolic=['dark_phenolic','dark_phenolic_worktop'].includes(m.name),steel=m.name==='baked_charcoal_steel'||m.name==='baked_white_powder_coat'||m.name==='ral9002_polyester'||m.name==='powder_coated_aluminium'||m.name==='blue_powder_coated_steel'||m.name==='light_powder_coated_steel'||m.name==='powdercoat_light_case'||m.name==='powdercoat_LCP_blue';
  if(!(copper||phenolic||steel))return;
  const cAmp=copper?.056:phenolic?.022:.032, rAmp=copper?.13:phenolic?.050:.08;
  const period=copper?.0625:phenolic?.091:.0833;
  const copperMottle=copper?'\nfloat fm=texture2D(finishGrain,fgPos.xy/14.336).r; diffuseColor.rgb *= (1.0+(fm-.5)*.45);':'';
  m.onBeforeCompile=shader=>{
   shader.uniforms.finishGrain={value:grain};
   shader.vertexShader=shader.vertexShader.replace('#include <common>','#include <common>\nvarying vec3 fgPos; varying vec3 fgNormal;').replace('#include <begin_vertex>','#include <begin_vertex>\nfgPos=(modelMatrix*vec4(transformed,1.0)).xyz; fgNormal=normalize(mat3(modelMatrix)*objectNormal);');
   shader.fragmentShader=shader.fragmentShader.replace('#include <common>','#include <common>\nuniform sampler2D finishGrain; varying vec3 fgPos; varying vec3 fgNormal;').replace('#include <color_fragment>',`#include <color_fragment>\nvec3 fw=pow(abs(normalize(fgNormal)),vec3(4.0));fw/=max(fw.x+fw.y+fw.z,.001);vec3 fp=fgPos/${period.toFixed(4)};float fg=texture2D(finishGrain,fp.yz).r*fw.x+texture2D(finishGrain,fp.xz).r*fw.y+texture2D(finishGrain,fp.xy).r*fw.z;diffuseColor.rgb *= (1.0+(fg-.5)*${cAmp.toFixed(4)});${copperMottle}`).replace('#include <roughnessmap_fragment>',`#include <roughnessmap_fragment>\nroughnessFactor=clamp(roughnessFactor+(fg-.5)*${rAmp.toFixed(4)},0.0,1.0);`);
  };m.customProgramCacheKey=()=>`coldwatch-finish-v2-${m.name}`;m.needsUpdate=true;
 };
 const apply=(model,{furniture=false}={})=>{const seen=new Set();model.traverse(o=>{if(!o.isMesh)return;o.castShadow=true;o.receiveShadow=true;for(const m of(Array.isArray(o.material)?o.material:[o.material]))if(!seen.has(m)){seen.add(m);finish(m,furniture)}})};
 return{apply,dispose:()=>{grain.dispose();furnitureEnv?.dispose();furnitureEnv=null;}};
}
export function studioRenderer(canvas){const r=new THREE.WebGLRenderer({canvas,antialias:true,alpha:false,powerPreference:"high-performance",preserveDrawingBuffer:true});r.setPixelRatio(1);r.setSize(1536,1536,false);r.outputColorSpace=THREE.SRGBColorSpace;r.toneMapping=THREE.ACESFilmicToneMapping;r.toneMappingExposure=1.10;r.shadowMap.enabled=true;r.shadowMap.type=THREE.PCFShadowMap;r.shadowMap.autoUpdate=false;return r;}
export function inspectionLights(scene,extent){scene.add(new THREE.HemisphereLight(0xf7fbff,0xd1d4da,1.0));const key=new THREE.DirectionalLight(0xfff7ed,2.4);key.position.set(-.65*extent,1.6*extent,1.05*extent);key.castShadow=true;key.shadow.mapSize.set(2048,2048);Object.assign(key.shadow.camera,{left:-1.1*extent,right:1.1*extent,top:1.1*extent,bottom:-1.1*extent,near:.01,far:6*extent});key.shadow.camera.updateProjectionMatrix();key.shadow.intensity=.5;key.shadow.radius=4;key.shadow.bias=-.00008;key.shadow.normalBias=.00045;scene.add(key);for(const [pos,i] of [[[1.1,.6,.55],.82],[[.2,.7,-1.1],.72]]){const l=new THREE.DirectionalLight(0xffffff,i);l.position.set(...pos.map(a=>a*extent));scene.add(l)}}

