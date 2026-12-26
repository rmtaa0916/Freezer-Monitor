// LCP incident photo: fine-speckled warm gray glossy floor. Finish parameters
// are illustrative optical estimates, not measured material or a photo scan.
import * as T from 'three';
import {equipFloorReflection} from './room-floor-reflection.mjs';
export const FLOOR_FINISH=Object.freeze({roughness:.32,metalness:0,clearcoat:.22,clearcoatRoughness:.16,tileResolution:256,repeat:[9,8],bumpScale:.00018});
export function createFloorFinish(){
 const f=FLOOR_FINISH,n=f.tileResolution,bytes=new Uint8Array(n*n*4);
 let seed=36919;
 for(let i=0;i<n*n;i++){
   seed=(Math.imul(seed,1664525)+1013904223)>>>0;
   const g=(seed>>>24)-128,j=i*4;
   bytes[j]=Math.round(128+g*.42);bytes[j+1]=Math.round(195+g*.17);bytes[j+2]=128;bytes[j+3]=255;
 }
 // One shared texture, two channels, mipmaps to suppress aliasing.
 const detail=new T.DataTexture(bytes,n,n,T.RGBAFormat);
 detail.wrapS=detail.wrapT=T.RepeatWrapping;detail.repeat.set(...f.repeat);
 detail.magFilter=T.LinearFilter;detail.minFilter=T.LinearMipmapLinearFilter;detail.generateMipmaps=true;detail.anisotropy=2;detail.needsUpdate=true;
 const material=new T.MeshPhysicalMaterial({color:'#ffffff',roughness:f.roughness,metalness:f.metalness,clearcoat:f.clearcoat,clearcoatRoughness:f.clearcoatRoughness,bumpMap:detail,bumpScale:f.bumpScale,roughnessMap:detail});
 material.name='illustrative glossy fine-speckled floor';material.addEventListener('dispose',()=>detail.dispose());
 return equipFloorReflection(material);
}
