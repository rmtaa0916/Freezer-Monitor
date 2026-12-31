// Projected equipment landmarks with chapter-specific editorial callouts.
export function createSpatialGraphics({THREE,camera,bounds,root}){
 const layer=document.createElement('div');layer.style.cssText='position:absolute;inset:0;pointer-events:none;overflow:hidden';
 const points=[['CRYOSTORAGE','Equipment envelope',.5,.85,.95],['PRESERVATION','Insulated cabinet',.82,.5,.95],['MONITORING','Operational context',.5,.25,.95]];
 const nodes=points.map(([title,sub,x,y,z])=>{
  const anchor=new THREE.Vector3(bounds.min.x+(bounds.max.x-bounds.min.x)*x,bounds.min.y+(bounds.max.y-bounds.min.y)*y,bounds.min.z+(bounds.max.z-bounds.min.z)*z);
  const el=document.createElement('div');el.style.cssText='position:absolute;display:none;max-width:150px;color:#d9f5ff;font:600 10px system-ui;letter-spacing:.12em;border-left:1px solid #a7e5f5;padding:6px 9px;background:#071722d9;white-space:normal';
  const label=document.createElement('div');label.textContent=title;const detail=document.createElement('div');detail.textContent=sub;detail.style.cssText='font-weight:400;letter-spacing:0;margin-top:4px';el.append(label,detail);layer.append(el);return {anchor,el};
 });
 const v=new THREE.Vector3();let last=-1;
 root.append(layer);
 return {frame({index,progress},level){if(index!==last){for(let i=0;i<nodes.length;i++)nodes[i].el.style.display=i===(index===2?1:index===3?2:index===0?0:-1)?'block':'none';last=index}const n=nodes[index===2?1:index===3?2:index===0?0:-1];if(!n)return;v.copy(n.anchor).project(camera);const visible=level!=='compact'&&v.z>=-1&&v.z<=1&&Math.abs(v.x)<.75&&v.y>-.65&&v.y<.85; n.el.style.visibility=visible?'visible':'hidden';if(visible){n.el.style.left=Math.max(48,Math.min(78,(v.x+1)*50))+'%';n.el.style.top=((1-v.y)*50)+'%';n.el.style.opacity=String(Math.min(1,progress*6,(1-progress)*6))}},finish(){layer.remove()}};
}
