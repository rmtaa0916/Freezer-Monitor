/* Sculta geometry remains untouched. Inspection-only optical calibration based on labware-3d-viewer-v28/orbit.mjs, 38fa5b2. Procedural finish is an approximation of observed textured baked coating; not a scanned texture. */
import * as THREE from 'three';
import {POWDER_ROUGHNESS} from './room-powder-roughness.mjs';
import {createFurnitureMetalEnvironment,FURNITURE_ENV} from './room-metal-environment.mjs';
export function createOptics({roomMode=false}={}){
 const n=256, data=new Uint8Array(n*n*4);let seed=51731;
 for(let i=0;i<n*n;i++){seed=(Math.imul(seed,1664525)+1013904223)>>>0;const g=Math.round(72+112*(seed/4294967295));data.set([g,g,g,255],i*4)}
 const grain=new THREE.DataTexture(data,n,n,THREE.RGBAFormat);grain.wrapS=grain.wrapT=THREE.RepeatWrapping;grain.magFilter=THREE.LinearFilter;grain.minFilter=THREE.LinearMipmapLinearFilter;grain.generateMipmaps=true;grain.needsUpdate=true;
 const scan=Uint8Array.from(atob(POWDER_ROUGHNESS),c=>c.charCodeAt(0));
 const powderData=new Uint8Array(scan.length*4);for(let i=0;i<scan.length;i++)powderData.set([scan[i],scan[i],scan[i],255],i*4);
 const powder=new THREE.DataTexture(powderData,256,256,THREE.RGBAFormat);powder.wrapS=powder.wrapT=THREE.RepeatWrapping;powder.magFilter=THREE.LinearFilter;powder.minFilter=THREE.LinearMipmapLinearFilter;powder.generateMipmaps=true;powder.needsUpdate=true;
 let furnitureEnv=null;
 const env=()=>furnitureEnv??(furnitureEnv=createFurnitureMetalEnvironment());
 const brushedNames=new Set(['brushed_shelf_304','satin_stainless_bin','satin_stainless_tray','brushed_pull','brushed_stainless','brushed_stainless_steel','internal_aluminium_spacer','satin_brushed_stainless_steel']);
 const polymerNames=new Set(['black_moulded_pu','black_caster','black_caster_housing','blue_caster_tread','black_molded_endcap','black_molded_bin_base','black_non_slip_bin_tread','black_molded_bin_lid','blue_polyolefin_tote_body','blue_polyolefin_tote_lid']);
 const glazingReflection=m=>{
  if(!roomMode)return;
  m.envMapIntensity=.58;
  m.onBeforeCompile=shader=>{shader.fragmentShader=shader.fragmentShader.replace('#include <opaque_fragment>',`
float glancing=pow(1.-clamp(abs(dot(normalize(normal),normalize(vViewPosition))),0.,1.),4.);
diffuseColor.a=clamp(diffuseColor.a+.42*glancing,.1,.76);
#include <opaque_fragment>`);};
  m.customProgramCacheKey=()=> 'coldwatch-glass-fresnel-v1';
 };
 const finish=(m,furniture)=>{
  const brushed=brushedNames.has(m.name),polymer=polymerNames.has(m.name);
  if(furniture&&m.name==='tempered_glass_5mm'&&m.isMeshPhysicalMaterial){m.opacity=roomMode?.18:1;m.transparent=roomMode;m.transmission=roomMode?0:.90;m.roughness=.10;m.thickness=.005;m.ior=1.5;m.depthWrite=!roomMode;m.envMap=env();m.envMapIntensity=FURNITURE_ENV.glassIntensity;glazingReflection(m);m.needsUpdate=true;return;}
  if(m.metalness>=.4){m.envMap=env();m.envMapIntensity=FURNITURE_ENV.metalIntensity;m.needsUpdate=true;}
  if(m.name==='clear_float_glass_4mm'&&m.isMeshPhysicalMaterial){m.opacity=roomMode?.28:1;m.transparent=roomMode;m.transmission=roomMode?0:.96;m.roughness=.04;m.thickness=.004;m.ior=1.5;m.depthWrite=!roomMode;m.envMap=env();m.envMapIntensity=.36;glazingReflection(m);m.needsUpdate=true;return;}
  if(m.name==='prismatic_acrylic_smooth_face'&&m.isMeshPhysicalMaterial){m.opacity=roomMode?.84:1;m.transparent=roomMode;m.transmission=roomMode?0:.20;m.roughness=.25;m.thickness=.003175;m.ior=1.49;m.depthWrite=!roomMode;m.envMap=env();m.envMapIntensity=.22;m.needsUpdate=true;return;}
  if(m.name==='fluorescent_white_glass'){m.emissiveIntensity=0;return;}
  const copper=m.name==='copper_orange_baked_coating',phenolic=['dark_phenolic','dark_phenolic_worktop'].includes(m.name),steel=m.name==='baked_charcoal_steel'||m.name==='baked_white_powder_coat'||m.name==='ral9002_polyester'||m.name==='powder_coated_aluminium'||m.name==='blue_powder_coated_steel'||m.name==='light_powder_coated_steel'||m.name==='powdercoat_light_case'||m.name==='powdercoat_LCP_blue'||m.name==='powdercoated_white_steel'||m.name==='enamel_fasteners'||m.name==='white_powder_coated_troffer';
  if(!(copper||phenolic||steel||brushed||polymer))return;
  if(polymer||steel||phenolic){m.envMap=env();m.envMapIntensity=polymer?.22:steel?.28:.25;}
  // Powdercoat is a dielectric even when its substrate is steel. Reflect
  // the photographed studio light in the actual finish, not bare metal.
  if(steel){m.metalness=.015;m.roughness=m.name.includes('blue')||m.name.includes('LCP')?.34:.43;if(m.name.includes('blue')||m.name.includes('LCP'))m.color.multiplyScalar(.86);}
  if(phenolic){m.metalness=.0;m.roughness=.36;}
  if(brushed){m.metalness=.93;m.roughness=.30;}
  if(polymer){m.metalness=0;m.roughness=m.name.includes('tote')?.38:Math.max(.55,m.roughness);}
  if(m.isMeshPhysicalMaterial&&(steel||phenolic||polymer)){m.clearcoat=steel?.23:phenolic?.14:.08;m.clearcoatRoughness=.27;}
  const cAmp=brushed?.028:polymer?.038:copper?.056:phenolic?.026:.040, rAmp=brushed?.085:polymer?.075:copper?.13:phenolic?.065:.10;
  const period=brushed?.042:polymer?.070:copper?.0625:phenolic?.045:.038;
  // Source-model coordinates keep a brushed direction attached to the object as it is rotated in the room.
  // Grain orientation is an illustrative optical treatment, not a measured finish micrograph.
  const stretch=m.name==='satin_stainless_bin'?'1.0,0.12,1.0':['brushed_shelf_304','satin_stainless_tray'].includes(m.name)?'0.12,1.0,1.0':'1.0,1.0,1.0';
  const posNormal=brushed?'fgPos=transformed; fgNormal=normalize(objectNormal);':'fgPos=(modelMatrix*vec4(transformed,1.0)).xyz; fgNormal=normalize(mat3(modelMatrix)*objectNormal);';
  const copperMottle=copper?'\nfloat fm=texture2D(finishGrain,fgPos.xy/14.336).r; diffuseColor.rgb *= (1.0+(fm-.5)*.45);':'';
  m.onBeforeCompile=shader=>{
   shader.uniforms.finishGrain={value:steel?powder:grain};
   shader.vertexShader=shader.vertexShader.replace('#include <common>','#include <common>\nvarying vec3 fgPos; varying vec3 fgNormal;').replace('#include <begin_vertex>','#include <begin_vertex>\n'+posNormal);
   shader.fragmentShader=shader.fragmentShader.replace('#include <common>','#include <common>\nuniform sampler2D finishGrain; varying vec3 fgPos; varying vec3 fgNormal;').replace('#include <color_fragment>',`#include <color_fragment>\nvec3 fw=pow(abs(normalize(fgNormal)),vec3(4.0));fw/=max(fw.x+fw.y+fw.z,.001);vec3 fp=fgPos/${period.toFixed(4)}*vec3(${stretch});float fg=texture2D(finishGrain,fp.yz).r*fw.x+texture2D(finishGrain,fp.xz).r*fw.y+texture2D(finishGrain,fp.xy).r*fw.z;diffuseColor.rgb *= (1.0+(fg-.5)*${cAmp.toFixed(4)});${copperMottle}`).replace('#include <roughnessmap_fragment>',`#include <roughnessmap_fragment>\nroughnessFactor=clamp(roughnessFactor+(fg-.5)*${rAmp.toFixed(4)},0.0,1.0);`);
  };m.customProgramCacheKey=()=>`coldwatch-finish-v4-${m.name}-${roomMode?'room':'studio'}`;m.needsUpdate=true;
 };
 const apply=(model,{furniture=false}={})=>{const seen=new Set();model.traverse(o=>{if(!o.isMesh)return;o.castShadow=true;o.receiveShadow=true;for(const m of(Array.isArray(o.material)?o.material:[o.material]))if(!seen.has(m)){seen.add(m);finish(m,furniture)}})};
 return{apply,dispose:()=>{grain.dispose();powder.dispose();furnitureEnv?.dispose();furnitureEnv=null;}};
}
export function studioRenderer(canvas){const r=new THREE.WebGLRenderer({canvas,antialias:true,alpha:false,powerPreference:"high-performance",preserveDrawingBuffer:true});r.setPixelRatio(1);r.setSize(1536,1536,false);r.outputColorSpace=THREE.SRGBColorSpace;r.toneMapping=THREE.ACESFilmicToneMapping;r.toneMappingExposure=1.10;r.shadowMap.enabled=true;r.shadowMap.type=THREE.PCFShadowMap;r.shadowMap.autoUpdate=false;return r;}
export function inspectionLights(scene,extent){scene.add(new THREE.HemisphereLight(0xf7fbff,0xd1d4da,1.0));const key=new THREE.DirectionalLight(0xfff7ed,2.4);key.position.set(-.65*extent,1.6*extent,1.05*extent);key.castShadow=true;key.shadow.mapSize.set(2048,2048);Object.assign(key.shadow.camera,{left:-1.1*extent,right:1.1*extent,top:1.1*extent,bottom:-1.1*extent,near:.01,far:6*extent});key.shadow.camera.updateProjectionMatrix();key.shadow.intensity=.5;key.shadow.radius=4;key.shadow.bias=-.00008;key.shadow.normalBias=.00045;scene.add(key);for(const [pos,i] of [[[1.1,.6,.55],.82],[[.2,.7,-1.1],.72]]){const l=new THREE.DirectionalLight(0xffffff,i);l.position.set(...pos.map(a=>a*extent));scene.add(l)}}

