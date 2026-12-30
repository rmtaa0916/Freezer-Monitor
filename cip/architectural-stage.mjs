// Cinematic-only architectural set, owned and disposed by the entry.
export function createArchitecturalStage({THREE,scene,renderer,bounds}){
 const group=new THREE.Group();group.name='CIP architectural set';
 const materials=[],geometries=[];
 const material=(color,roughness,metalness=0,emissive=0)=>{const m=new THREE.MeshStandardMaterial({color,roughness,metalness,emissive,emissiveIntensity:.65});materials.push(m);return m};
 const steel=material(0x8799a5,.38,.65),dark=material(0x25343e,.68,.15),white=material(0xc5e0e8,.42,.15,0x64818c);
 const box=(w,h,d,m,x,y,z)=>{const g=new THREE.BoxGeometry(w,h,d);geometries.push(g);const mesh=new THREE.Mesh(g,m);mesh.position.set(x,y,z);group.add(mesh);return mesh};
 const cx=(bounds.min.x+bounds.max.x)/2,cz=(bounds.min.z+bounds.max.z)/2;
 const h=bounds.max.y-bounds.min.y,w=bounds.max.x-bounds.min.x;
 const top=bounds.max.y+.38,back=bounds.min.z-.32;
 // Freestanding equipment surround, not replacement room geometry.
 for(const side of [-1,1]){
  const x=cx+side*(w/2+.24);
  box(.045,h+.38,.07,steel,x,top-(h+.38)/2,back);
  box(.018,h+.26,.025,white,x,top-(h+.26)/2,back+.055);
 }
 box(w+.53,.055,.08,steel,cx,top,back);
 box(w+.44,.025,.035,white,cx,top-.055,back+.045);
 box(w+.55,.035,.12,dark,cx,bounds.min.y+.035,back);
 // Procedural studio environment, generated once, no remote asset.
 let target=null,previous=scene.environment,active=false;
 function begin(){if(active)return;active=true;scene.add(group);
  if(previous||!renderer?.isWebGLRenderer)return;
  const studio=new THREE.Scene(),g=new THREE.BoxGeometry(1,1,1),panels=[];
  try{
   studio.background=new THREE.Color(0x43535e);
   for(const [x,y,z,sx,sy,sz,color] of [[-3,2,1,.2,4,3,0xffffff],[3,2,-1,.2,3,2,0x91d4ed],[0,4,0,4,.1,3,0xd9e8f0]]){
    const m=new THREE.MeshBasicMaterial({color});panels.push(m);const o=new THREE.Mesh(g,m);o.position.set(x,y,z);o.scale.set(sx,sy,sz);studio.add(o);
   }
   const pmrem=new THREE.PMREMGenerator(renderer);try{target=pmrem.fromScene(studio,.08,.1,20);scene.environment=target.texture}finally{pmrem.dispose()}
  }finally{g.dispose();for(const m of panels)m.dispose()}
 }
 return {begin,quality(level){group.visible=level!=='compact'},finish(){if(!active)return;active=false;scene.remove(group);scene.environment=previous;target?.dispose();for(const g of geometries)g.dispose();for(const m of materials)m.dispose()},get count(){return group.children.length}};
}
