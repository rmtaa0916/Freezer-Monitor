// Offline optical bake only: original native Sculta meshes are not edited.
// Install pinned three-mesh-bvh@0.9.5 and three@0.187.0 in a separate cache.
// Usage: BVH_MODULE=/path/to/three-mesh-bvh/src/index.js node scripts/bake-room-contact-ao.mjs
import * as T from 'three';
import {ROOM_ASSETS} from '../src/model/room-assets-data.js';
import {gzipSync,gunzipSync} from 'node:zlib';
import {createHash} from 'node:crypto';
import {writeFileSync} from 'node:fs';
import {pathToFileURL} from 'node:url';
const {MeshBVH}=await import(pathToFileURL(process.env.BVH_MODULE).href);
const out={},stats=[];
const axis=[new T.Vector3(1,0,0),new T.Vector3(0,1,0),new T.Vector3(0,0,1)],pairs=[[1,2],[0,2],[0,1]];
const samples=24;
for(const a of ROOM_ASSETS){
 const raw=gunzipSync(Buffer.from(a.gzip,'base64')),len=raw.readUInt32LE(12),json=JSON.parse(raw.subarray(20,20+len)),bin=20+len+8;
 const positions=[],indices=[],bounds=new T.Box3();let vertexOffset=0;
 const decomposed=[];
 function iter(i,parent){const node=json.nodes[i],m=node.matrix?new T.Matrix4().fromArray(node.matrix):new T.Matrix4().compose(new T.Vector3(...(node.translation||[0,0,0])),new T.Quaternion(...(node.rotation||[0,0,0,1])),new T.Vector3(...(node.scale||[1,1,1])));m.premultiply(parent);if(node.mesh!==undefined)decomposed.push([node,m]);for(const ch of node.children||[])iter(ch,m);}
 for(const i of json.scenes[json.scene??0].nodes)iter(i,new T.Matrix4());
 for(const [node,matrix] of decomposed){
  for(const p of json.meshes[node.mesh].primitives){
   const m=json.materials[p.material],acc=json.accessors[p.attributes.POSITION],v=json.bufferViews[acc.bufferView],off=bin+(v.byteOffset||0)+(acc.byteOffset||0),stride=v.byteStride||12;
   if(acc.componentType!==5126||acc.type!=='VEC3'||p.mode!==4)throw Error('mesh format');
   const opaque=m.alphaMode!=='BLEND'&&!m.extensions?.KHR_materials_transmission;
   for(let i=0;i<acc.count;i++){const i0=off+stride*i;const pt=new T.Vector3(raw.readFloatLE(i0),raw.readFloatLE(i0+4),raw.readFloatLE(i0+8)).applyMatrix4(matrix);bounds.expandByPoint(pt);if(opaque)positions.push(...pt.toArray());}
   if(!opaque)continue;
   const ia=json.accessors[p.indices],iv=json.bufferViews[ia.bufferView],io=bin+(iv.byteOffset||0)+(ia.byteOffset||0),read=ia.componentType===5123?(i=>raw.readUInt16LE(io+i*2)):ia.componentType===5125?(i=>raw.readUInt32LE(io+i*4)):null;if(!read)throw Error('index format');
   for(let i=0;i<ia.count;i++)indices.push(vertexOffset+read(i));vertexOffset+=acc.count;
  }
 }
 const geo=new T.BufferGeometry();geo.setAttribute('position',new T.Float32BufferAttribute(positions,3));geo.setIndex(indices);const tree=new MeshBVH(geo);
 const size=bounds.getSize(new T.Vector3()),min=bounds.min.toArray(),max=bounds.max.toArray(),delta=size.toArray(),extent=Math.max(...delta);
 const n=extent>.8?128:96,w=n*3,h=n*2,radius=Math.max(.028,Math.min(.135,extent*.18)),bias=Math.max(.00012,extent*.00035),buf=Buffer.alloc(w*h*4);
 const ray=new T.Ray(new T.Vector3(),new T.Vector3()),origin=new T.Vector3(),normal=new T.Vector3(),tangent=new T.Vector3(),bitangent=new T.Vector3(),d=new T.Vector3(),hitRay=new T.Ray(new T.Vector3(),new T.Vector3());let hits=0,occluded=0,mean=0;
 for(let ax=0;ax<3;ax++)for(let sign=0;sign<2;sign++){
  const face=ax*2+sign,row=Math.floor(face/3),col=face%3,[u,v]=pairs[ax];const side=sign?1:-1;ray.direction.copy(axis[ax]).multiplyScalar(-side);
  for(let y=0;y<n;y++)for(let x=0;x<n;x++){
   origin.setComponent(ax,sign?max[ax]+.005:min[ax]-.005).setComponent(u,min[u]+delta[u]*(x+.5)/n).setComponent(v,min[v]+delta[v]*(y+.5)/n);
   ray.origin.copy(origin);const hit=tree.raycastFirst(ray,T.DoubleSide,0,delta[ax]+.012);
   const at=((row*n+y)*w+col*n+x)*4;buf[at]=255;
   if(!hit)continue;hits++;
   normal.copy(hit.face.normal).normalize();if(normal.dot(ray.direction)>0)normal.negate();
   tangent.crossVectors(Math.abs(normal.y)<.88?axis[1]:axis[0],normal).normalize();bitangent.crossVectors(normal,tangent);
   hitRay.origin.copy(hit.point).addScaledVector(normal,bias);
   let occ=0;
   for(let k=0;k<samples;k++){
    const r=Math.sqrt((k+.5)/samples),z=Math.sqrt(1-r*r),phi=k*2.399963229728653+((x*13+y*29+face*19)%53)*.1185;
    d.copy(normal).multiplyScalar(z).addScaledVector(tangent,r*Math.cos(phi)).addScaledVector(bitangent,r*Math.sin(phi));
    hitRay.direction.copy(d);const h2=tree.raycastFirst(hitRay,T.DoubleSide,bias*.30,radius);
    if(h2)occ+=Math.pow(1-h2.distance/radius,.75);
   }
   const ao=Math.max(.28,1-occ/samples*.92),depth=Math.round(T.MathUtils.clamp((hit.point.getComponent(ax)-min[ax])/Math.max(delta[ax],.00001),0,1)*65535);
   buf[at]=Math.round(ao*255);buf[at+1]=depth>>8;buf[at+2]=depth&255;buf[at+3]=255;mean+=ao;if(ao<.95)occluded++;
  }
 }
 const gz=gzipSync(buf,{level:9});out[a.name]={n,min,delta,radius,bias,sourceSha:createHash('sha256').update(raw).digest('hex'),gzip:gz.toString('base64')};
 stats.push({name:a.name,grid:n,raysPerHit:samples,hits,occluded,meanAO:mean/hits,compressedBytes:gz.length,sourceSha:out[a.name].sourceSha});console.log(stats.at(-1));geo.dispose();
}
writeFileSync('src/model/room-ao-data.mjs','// Deterministic ambient-occlusion and depth atlases from original Sculta triangles. No geometry changes.\nexport const ROOM_AO='+JSON.stringify(out)+';\n');
writeFileSync('room-assets/realism-ao-proof.json',JSON.stringify({method:'six orthographic surface projections, deterministic cosine hemisphere raycast, exact source hashes, no mesh edits',samples,stats},null,2)+'\n');
