import * as T from 'three';
import {HDRI_DATA} from './room-hdri-data.mjs';
// Photographed lighting, not a room photograph or surveyed reflection.
// Poly Haven Studio Small 03, Greg Zaal (CC0), linear 256x128 half-float.
// One shared, prefiltered reflection field; no per-frame probe or extra light.
export const FURNITURE_ENV=Object.freeze({width:256,height:128,metalIntensity:.48,glassIntensity:.20});
export function createFurnitureMetalEnvironment(){
 const raw=Uint8Array.from(atob(HDRI_DATA),c=>c.charCodeAt(0));
 const src=new DataView(raw.buffer),data=new Uint16Array(raw.length/2);
 for(let i=0;i<data.length;i++)data[i]=src.getUint16(i*2,true);
 const map=new T.DataTexture(data,FURNITURE_ENV.width,FURNITURE_ENV.height,T.RGBAFormat,T.HalfFloatType);
 map.mapping=T.EquirectangularReflectionMapping;map.colorSpace=T.LinearSRGBColorSpace;
 // HDRLoader's equirectangular row convention.
 map.flipY=true;map.magFilter=T.LinearFilter;map.minFilter=T.LinearFilter;
 map.generateMipmaps=false;map.needsUpdate=true;return map;
}
