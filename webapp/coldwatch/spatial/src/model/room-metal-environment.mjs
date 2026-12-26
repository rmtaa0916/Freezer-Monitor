import * as T from 'three';
// Low-resolution, neutral analytical studio environment for catalog furniture
// metal only. No actual-room panorama, no new dynamic light or per-frame
// reflection pass. Three.js prefilters once at asset preparation.
export const FURNITURE_ENV=Object.freeze({width:128,height:64,metalIntensity:.78,glassIntensity:.36});
export function createFurnitureMetalEnvironment(){
 const {width:w,height:h}=FURNITURE_ENV,data=new Uint8Array(w*h*4);
 const normalize=a=>{const n=Math.hypot(...a);return a.map(v=>v/n)};
 const panels=[normalize([-.6,1,.15]),normalize([.65,1,-.22])];
 for(let y=0;y<h;y++)for(let x=0;x<w;x++){
  const phi=(x+.5)/w*Math.PI*2,theta=(y+.5)/h*Math.PI;
  const dir=[Math.sin(theta)*Math.cos(phi),Math.cos(theta),Math.sin(theta)*Math.sin(phi)];
  const upper=Math.max(0,dir[1]),lower=Math.max(0,-dir[1]);
  const band=.25+.19*upper+.07*lower;
  const highlights=panels.reduce((sum,p)=>sum+Math.max(0,Math.pow(Math.max(0,dir.reduce((n,v,i)=>n+v*p[i],0)),40))*.45,0);
  const k=(y*w+x)*4;data[k]=Math.round(Math.min(1,band+highlights)*255);
  data[k+1]=Math.round(Math.min(1,band*1.025+highlights)*255);
  data[k+2]=Math.round(Math.min(1,band*1.05+highlights*.97)*255);data[k+3]=255;
 }
 const map=new T.DataTexture(data,w,h,T.RGBAFormat);
 map.mapping=T.EquirectangularReflectionMapping;map.colorSpace=T.LinearSRGBColorSpace;
 map.magFilter=map.minFilter=T.LinearFilter;map.generateMipmaps=false;map.needsUpdate=true;return map;
}
