export function createImmersionLighting({THREE,scene,bounds,lights}){
 const center=bounds.getCenter(new THREE.Vector3()),size=bounds.getSize(new THREE.Vector3()),group=new THREE.Group();
 const originals=lights.filter(Boolean).map(l=>[l,l.intensity]);
 const rig=[new THREE.DirectionalLight(0xfff4e5,3),new THREE.DirectionalLight(0xc2e6ff,1),new THREE.DirectionalLight(0x9ad9ff,2)];
 [[-3,4,3],[3,1,2],[1,3,-3]].forEach((p,i)=>{rig[i].position.copy(center).add(new THREE.Vector3(...p));rig[i].target.position.copy(center);group.add(rig[i],rig[i].target)});
 const canvas=document.createElement('canvas');canvas.width=canvas.height=128;const ctx=canvas.getContext('2d'),grad=ctx.createRadialGradient(64,64,5,64,64,64);grad.addColorStop(0,'rgba(0,0,0,.5)');grad.addColorStop(1,'rgba(0,0,0,0)');ctx.fillStyle=grad;ctx.fillRect(0,0,128,128);
 const texture=new THREE.CanvasTexture(canvas),g=new THREE.PlaneGeometry(size.x*1.8,size.z*1.8),m=new THREE.MeshBasicMaterial({map:texture,transparent:true,depthWrite:false,polygonOffset:true,polygonOffsetFactor:-1}),shadow=new THREE.Mesh(g,m);
 shadow.rotation.x=-Math.PI/2;shadow.position.set(center.x,bounds.min.y+.012,center.z);group.add(shadow);
 const cues=[[2.4,1.2,1.8],[3.6,.65,2.8],[3.2,1.4,1.6],[2.1,.9,3.2],[0,0,0]];
 return {begin(){scene.add(group)},frame({index,progress}){const a=cues[index],b=cues[Math.min(index+1,4)],t=progress*progress*(3-2*progress);rig.forEach((l,i)=>l.intensity=a[i]+(b[i]-a[i])*t);for(const [l,v] of originals)l.intensity=v*(.35+.65*(index===4?progress:0))},finish(){scene.remove(group);for(const [l,v] of originals)l.intensity=v;g.dispose();m.dispose();texture.dispose()}};
}
