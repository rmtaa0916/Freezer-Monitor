import * as T from 'three';
const names=new Set(['workstation','stool-ch040','medik-mk-s06a','metro-1836fs-54ps','kwc-fg12l-2030066009']);
// Rasterize actual closed Sculta mesh footprints. Separate contact (near
// floor) from broader diffuse occlusion. Baked once into existing floor
// map, not an added render pass or extra draw call. No survey claim.
export function bakeFurnitureContact(group,finish){
 const n=1024, canvas=()=>{const c=document.createElement('canvas');c.width=c.height=n;return c};
 const broad=canvas(),tight=canvas(),bc=broad.getContext('2d'),tc=tight.getContext('2d');
 group.updateMatrixWorld(true);let triangles=0,contactTriangles=0;
 const a=new T.Vector3(),b=new T.Vector3(),c=new T.Vector3(),proj=p=>[(p.x+3.5)/7*n,(p.z+1.45)/6.05*n];
 const path=(ctx,p,q,r)=>{const area=(q[0]-p[0])*(r[1]-p[1])-(q[1]-p[1])*(r[0]-p[0]);if(Math.abs(area)<.001)return false;ctx.moveTo(...p);ctx.lineTo(...(area>0?q:r));ctx.lineTo(...(area>0?r:q));ctx.closePath();return true};
 for(const model of group.children){
  if(!names.has(model.name))continue;
  model.traverse(o=>{
   if(!o.isMesh||o.material.transparent)return;
   const pos=o.geometry.attributes.position,idx=o.geometry.index,num=idx?idx.count:pos.count;
   bc.beginPath();tc.beginPath();
   for(let i=0;i+2<num;i+=3){
    a.fromBufferAttribute(pos,idx?idx.getX(i):i).applyMatrix4(o.matrixWorld);
    b.fromBufferAttribute(pos,idx?idx.getX(i+1):i+1).applyMatrix4(o.matrixWorld);
    c.fromBufferAttribute(pos,idx?idx.getX(i+2):i+2).applyMatrix4(o.matrixWorld);
    const p=proj(a),q=proj(b),r=proj(c);
    if(path(bc,p,q,r))triangles++;
    if(Math.max(a.y,b.y,c.y)<.18&&path(tc,p,q,r))contactTriangles++;
   }
   bc.fillStyle='#172329';bc.fill();tc.fillStyle='#172329';tc.fill();
  });
 }
 const f=finish.getContext('2d');f.save();f.setTransform(1,0,0,1,0,0);
 f.globalAlpha=.20;f.filter='blur(9px)';f.drawImage(broad,0,0,finish.width,finish.height);
 f.globalAlpha=.53;f.filter='blur(1.6px)';f.drawImage(tight,0,0,finish.width,finish.height);
 f.restore();return {triangles,contactTriangles};
}
