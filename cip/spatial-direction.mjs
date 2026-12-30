// Borrow existing lights, never add draw calls or change alarm colors.
import {smooth} from './direction.mjs';
const cues=[[.78,.72,1.12],[1.08,.82,1.18],[.94,1.02,1.05],[1,1,1]];
export function createLightDirection(lights=[]){
 const saved=lights.filter(x=>x&&Number.isFinite(x.intensity)).map(light=>({light,intensity:light.intensity}));
 let active=true;
 return {frame({index,progress}){if(!active)return;const t=smooth(progress),a=cues[index]??cues[3],b=cues[index+1]??cues[3];for(let i=0;i<saved.length;i++){const s=saved[i],j=Math.min(i,2);s.light.intensity=s.intensity*(a[j]+(b[j]-a[j])*t)}},finish(){if(!active)return;active=false;for(const s of saved)s.light.intensity=s.intensity}};
}
// Fit existing authored shots around actual equipment bounds, bounded to avoid extreme camera motion.
export function fitPoses(poses,bounds,aspect=1){
 if(!bounds||!bounds.min||!bounds.max)return poses;
 const lo=bounds.min,hi=bounds.max;
 const cx=(lo.x+hi.x)/2,cy=(lo.y+hi.y)/2,cz=(lo.z+hi.z)/2;
 const w=hi.x-lo.x,h=hi.y-lo.y,d=hi.z-lo.z;
 if(![cx,cy,cz,w,h,d,aspect].every(Number.isFinite)||Math.min(w,h,d)<=0||aspect<=0)return poses;
 const limit=(x,a,b)=>Math.max(a,Math.min(b,x));
 const dx=limit(cx,-.65,.65),dy=limit(cy-1,-.45,.45),dz=limit(cz-.2,-.65,.65);
 return poses.map(p=>{
  const x=p.position[0]-p.target[0],y=p.position[1]-p.target[1],z=p.position[2]-p.target[2];
  const distance=Math.hypot(x,y,z),half=Math.tan(p.fov*Math.PI/360);
  const needed=Math.max(h/2,w/(2*Math.min(aspect,1)))/half+d*.3;
  const scale=limit(Math.max(1,needed/distance),1,1.35);
  const target=[p.target[0]+dx,p.target[1]+dy,p.target[2]+dz];
  return {...p,target,position:[target[0]+x*scale,target[1]+y*scale,target[2]+z*scale]};
 });
}
