export function createNarrative({THREE:T,scene,bounds,model}){
 const g=new T.Group(), racks=new T.Group(), optics=new T.Group();
 g.name='R21 illustrative narrative';g.add(racks,optics);
 const b=bounds.getSize(new T.Vector3()),c=bounds.getCenter(new T.Vector3());
 const mat=color=>new T.MeshBasicMaterial({color});
 const rack=mat(0x819ba9),vial=mat(0x9bdced),cap=mat(0xe4f6ff);
 const mesh=(geo,m,x,y,z,parent)=>{const o=new T.Mesh(geo,m);o.position.set(x,y,z);parent.add(o);return o};
 const x=c.x,z=c.z;
 const shell=new T.LineSegments(new T.EdgesGeometry(new T.BoxGeometry(b.x*.62,b.y*.78,b.z*.58)),new T.LineBasicMaterial({color:0x70d7ed}));shell.position.set(x,bounds.min.y+b.y*.48,z);racks.add(shell);
 const shelf=new T.BoxGeometry(b.x*.52,b.y*.012,b.z*.48),vg=new T.CylinderGeometry(b.x*.022,b.x*.022,b.y*.065,10),cg=new T.CylinderGeometry(b.x*.025,b.x*.025,b.y*.014,10);
 const rows=[];
 for(let r=0;r<4;r++){const row=new T.Group();racks.add(row);rows.push(row);const y=bounds.min.y+b.y*(.24+r*.16);
 mesh(shelf,rack,x,y,z,row);
 for(let i=0;i<6;i++)for(let j=0;j<3;j++){const vx=x+b.x*(i-2.5)*.078,vz=z+b.z*(j-1)*.13;mesh(vg,vial,vx,y+b.y*.045,vz,row);mesh(cg,cap,vx,y+b.y*.085,vz,row);}}
 const rig=scene.getObjectByName('Illustrative freezer-facing camera rig');
 const lens=rig?.getObjectByName('lens glass')||rig?.getObjectByName('CAMERA_LENS');
 const origin=lens?lens.getWorldPosition(new T.Vector3()):null;
 const controller=model?.getObjectByName('controller face — advisory reading only');
 const target=controller?controller.getWorldPosition(new T.Vector3()):new T.Vector3(c.x-b.x*.08,bounds.min.y+b.y*.74,bounds.max.z);
 const validOptics=!!lens&&!!controller;const source=origin||target.clone();
 const points=[source,...[[-.09,-.04],[.09,-.04],[.09,.04],[-.09,.04]].flatMap(([dx,dy])=>[target.clone().add(new T.Vector3(dx*b.x,dy*b.y,0)),source])];
 const lines=new T.Line(new T.BufferGeometry().setFromPoints(points),new T.LineBasicMaterial({color:0x7de5ff,transparent:true,opacity:.95}));optics.add(lines);
 const pulse=mesh(new T.SphereGeometry(b.x*.025,12,8),mat(0xffffff),0,0,0,optics);
 racks.visible=optics.visible=false;scene.add(g);const originalVisibility=model?.visible;
 return {frame(index,t){racks.visible=index===1;if(model)model.visible=index===1?false:originalVisibility;optics.visible=index===3&&validOptics;rows.forEach((r,i)=>{r.visible=t>i*.13;r.position.x=0});pulse.position.copy(source).lerp(target,(t*3)%1);lines.material.opacity=.65+.3*Math.sin(t*Math.PI)},finish(){if(model)model.visible=originalVisibility;scene.remove(g);const gs=new Set(),ms=new Set();g.traverse(o=>{if(o.geometry)gs.add(o.geometry);if(o.material)ms.add(o.material)});gs.forEach(o=>o.dispose());ms.forEach(o=>o.dispose())}};
}
