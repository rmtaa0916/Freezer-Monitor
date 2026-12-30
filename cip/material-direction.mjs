// Cinematic-only surface tuning. Do not touch display, emissive, transparent or textured surfaces.
export function createMaterialDirection(model,lights=[]){
 const saved=[],seen=new Set(),shadows=[];
 model?.traverse?.(object=>{
  if(!object.isMesh)return;
  for(const m of Array.isArray(object.material)?object.material:[object.material]){
   if(!m?.isMeshStandardMaterial||seen.has(m)||m.transparent||m.map||m.roughnessMap||m.metalnessMap||m.emissiveMap||m.emissive?.getHex?.()>0||!Number.isFinite(m.roughness)||!Number.isFinite(m.metalness))continue;
   seen.add(m);
   // Restrict to already metallic surfaces; painted and polymer surfaces stay intact.
   if(m.metalness<.25)continue;
   saved.push({m,roughness:m.roughness,metalness:m.metalness});
  }
 });
 for(const light of lights){if(light?.isDirectionalLight&&light.shadow&&Number.isFinite(light.shadow.radius))shadows.push({shadow:light.shadow,radius:light.shadow.radius})}
 let active=false;
 return {begin(){if(active)return;active=true;for(const s of saved){s.m.roughness=Math.max(.32,s.roughness*.88);s.m.metalness=Math.min(.8,s.metalness*1.06)}for(const s of shadows)s.shadow.radius=Math.max(s.radius,2)},finish(){if(!active)return;active=false;for(const s of saved){s.m.roughness=s.roughness;s.m.metalness=s.metalness}for(const s of shadows)s.shadow.radius=s.radius},get count(){return saved.length}};
}
