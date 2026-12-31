import {luminaireBase64} from './luminaire-data.mjs';
// Shared physical architecture, owned by the scene.
export function createArchitecturalStage({THREE,scene,renderer,bounds,GLTFLoader,invalidate}){
 const group=new THREE.Group();group.name='Shared architectural set';
 const materials=[],geometries=[];
 const material=(color,roughness,metalness=0,emissive=0)=>{const m=new THREE.MeshStandardMaterial({color,roughness,metalness,emissive,emissiveIntensity:.65});materials.push(m);return m};
 const steel=material(0x8799a5,.38,.65),dark=material(0x25343e,.68,.15),white=material(0xc5e0e8,.42,.15,0x64818c);
 const box=(w,h,d,m,x,y,z)=>{const g=new THREE.BoxGeometry(w,h,d);geometries.push(g);const mesh=new THREE.Mesh(g,m);mesh.position.set(x,y,z);group.add(mesh);return mesh};
 const cx=(bounds.min.x+bounds.max.x)/2,cz=(bounds.min.z+bounds.max.z)/2;
 const h=bounds.max.y-bounds.min.y,w=bounds.max.x-bounds.min.x;
 const top=bounds.max.y+.38,back=bounds.min.z-.32;
 // Freestanding equipment surround, not replacement room geometry.
 // Recessed fixture housings and coherent ceiling plane, sized to equipment.
 const ceiling=material(0xd9dfe2,.82),trim=material(0x9ba8af,.48,.35),diffuser=material(0xf0f5f6,.55,0,0xc7dce5);
 const depth=bounds.max.z-bounds.min.z;const fallback=[];
 box(w+2.8,.045,depth+2.8,ceiling,cx,top+.43,cz);
 for(const side of [-1,1]){
  const x=cx+side*(w/2+.42);
  fallback.push(box(.17,.045,1.35,trim,x,top+.397,cz));
  fallback.push(box(.13,.012,1.28,diffuser,x,top+.369,cz));
 }
 // Low-profile skirting and service-wall joints behind the equipment.
 for(let i=-2;i<=2;i++)box(.008,h+.3,.012,trim,cx+i*(w+.5)/2,bounds.min.y+(h+.3)/2,back);
 box(w+2.4,.08,.035,trim,cx,bounds.min.y+.04,back);
 // Procedural studio environment, generated once, no remote asset.
 let target=null,previous=scene.environment,active=false,nativeRelease=null;
 function begin(){if(active)return;active=true;scene.add(group);
  const bytes=Uint8Array.from(atob(luminaireBase64),c=>c.charCodeAt(0));
  new GLTFLoader().parse(bytes.buffer,'',gltf=>{
   const asset=gltf.scene,gs=new Set(),ms=new Set();
   asset.traverse(o=>{if(o.isMesh){gs.add(o.geometry);for(const m of Array.isArray(o.material)?o.material:[o.material])ms.add(m)}});
   const release=()=>{for(const g of gs)g.dispose();for(const m of ms)m.dispose()};
   if(!active){release();return}
   nativeRelease=release;
   const fixtures=new THREE.Group();fixtures.name='Shared Sculta recessed luminaires';
   for(const side of [-1,1]){const fixture=asset.clone(true);fixture.rotation.y=Math.PI/2;fixture.position.set(cx+side*(w/2+.42),top+.397,cz);fixtures.add(fixture)}
   group.add(fixtures);for(const o of fallback)o.visible=false;renderer.shadowMap.needsUpdate=true;
   scene.userData.sharedLuminaire='native';invalidate?.();
  },()=>{scene.userData.sharedLuminaire='fallback'});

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
 return {begin,quality(level){group.visible=level!=='compact'},finish(){if(!active)return;active=false;scene.remove(group);nativeRelease?.();scene.environment=previous;target?.dispose();for(const g of geometries)g.dispose();for(const m of materials)m.dispose()},get count(){return group.children.length}};
}
