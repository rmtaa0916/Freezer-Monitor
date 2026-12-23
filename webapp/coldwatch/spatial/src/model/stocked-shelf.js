import * as T from 'three';
import {ConvexGeometry} from 'three/addons/geometries/ConvexGeometry.js';
import {createCryobox,createCryovial,createTubeRack,createPaxgeneTube} from './stock-labware.mjs';
import data from './stock-dummy-inventory.json';
export function createStockedShelf(freezer,render){
 const rows='ABCDEFGHI';let stock,seatMetrics={},stockReady=false,stockTask=null,idle=0,waiters=[],disposed=false;
 if(data.boxes.length!==17||data.boxes.reduce((n,b)=>n+Object.keys(b.slots).length,0)!==1139)throw Error('Demo inventory mismatch');
function visible(root){let points=[];root.updateMatrixWorld(true);root.traverse(o=>{if(!o.isMesh)return;for(let p=o;p;p=p.parent)if(!p.visible)return;let g=o.geometry;if(!g?.attributes?.position)return;let b;if(o.isInstancedMesh){if(!o.boundingBox)o.computeBoundingBox();b=o.boundingBox}else{if(!g.boundingBox)g.computeBoundingBox();b=g.boundingBox}if(!b||b.isEmpty())return;for(let x of [b.min.x,b.max.x])for(let y of [b.min.y,b.max.y])for(let z of [b.min.z,b.max.z])points.push(new T.Vector3(x,y,z).applyMatrix4(o.matrixWorld))});return points}
function bounds(root){return new T.Box3().setFromPoints(visible(root))}
function label(text,w=.1,h=.027){let c=document.createElement('canvas');c.width=512;c.height=128;let x=c.getContext('2d');x.fillStyle='#f7fafaff';x.beginPath();x.roundRect(3,3,506,122,14);x.fill();x.fillStyle='#193541';x.font='bold 42px Arial';x.textAlign='center';x.textBaseline='middle';x.fillText(text,256,64,490);let tx=new T.CanvasTexture(c);tx.colorSpace=T.SRGBColorSpace;let m=new T.Mesh(new T.PlaneGeometry(w,h),new T.MeshBasicMaterial({map:tx,transparent:true,depthWrite:false}));m.rotation.x=-Math.PI/2;return m}
function short(b){return (b.phase==='Validation'?'V':'D')+'-'+(b.kind.startsWith('Normal')?'N':'A')+b.name.split('_').at(-1)}
const rowFor=b=>b.phase==='Discovery'?(b.kind.startsWith('Normal')?0:2):(b.kind.startsWith('Normal')?1:3);
const colFor=b=>Number(b.name.split('_').at(-1))-1;
const sortV=new T.Vector3(),sortDir=new T.Vector3(),sortPos=new T.Vector3();
let shelfMoving=false;
function setShelfMoving(on){
 if(!stock||!stockReady)return;
 if(!stock.userData.motionMeshes){
  const list=[];
  stock.traverse(o=>{if(!o.isMesh||!o.visible)return;
   const g=o.geometry,tri=(g.index?.count||g.attributes.position.count)/3*(o.count||1);
   if(o.name==='Ribbed external screw cap'&&g.parameters?.points&&o.isInstancedMesh){
    const q=g.parameters,compact=new T.LatheGeometry(q.points,32,q.phiStart,q.phiLength);
    list.push({o,exact:g,compact,visible:o.visible});
   }else if(o.isInstancedMesh&&((!o.name&&o.count>10000&&tri>100000)||o.name==='81 curved lower vial-centering seats'||o.name==='deep 81 individual compartment walls')){
    list.push({o,visible:o.visible});
   }
  });stock.userData.motionMeshes=list
 }
 if(shelfMoving===on)return;shelfMoving=on;
 for(const m of stock.userData.motionMeshes){if(m.compact)m.o.geometry=on?m.compact:m.exact;else m.o.visible=on?false:m.visible}
 render()
}
function sortTransparentInstances(camera){if(!stockReady||!stock.visible)return;stock.updateWorldMatrix(true,true);camera.updateMatrixWorld(true);camera.getWorldDirection(sortDir);camera.getWorldPosition(sortPos);stock.traverse(o=>{const list=o.userData.sortedInstances;if(!list)return;for(let p=o;p;p=p.parent)if(!p.visible)return;for(const entry of list){sortV.setFromMatrixPosition(entry.matrix).applyMatrix4(o.matrixWorld).sub(sortPos);entry.depth=sortV.dot(sortDir)}list.sort((a,b)=>b.depth-a.depth);for(let i=0;i<list.length;i++){o.setMatrixAt(i,list[i].matrix);o.userData.lookup[i]=list[i].id}o.instanceMatrix.needsUpdate=true})}
function compactRib(w,h,d,r){const half=[w/2,h/2,d/2],points=[];for(let i=0;i<3;i++)for(let a of [-1,1])for(let b of [-1,1])for(let c of [-1,1]){const signs=[a,b,c];const v=half.map((x,j)=>(x-(i===j?0:r))*signs[j]);points.push(new T.Vector3(...v))}return new ConvexGeometry(points)}
function optimizeRepeatedCapRibs(root){root.traverse(o=>{if(!o.isInstancedMesh||o.count!==32||!o.material?.color)return;const g=o.geometry;if(g.type!=='RoundedBoxGeometry')return;g.computeBoundingBox();const size=g.boundingBox.getSize(new T.Vector3());if(size.y<.004||size.y>.007||size.x>.001)return;const next=compactRib(size.x,size.y,size.z,.000055);o.geometry=next;g.dispose()})}
function pickMeshes(root,placements,parent,kind){const b=bounds(root),size=b.getSize(new T.Vector3()),center=b.getCenter(new T.Vector3()),g=new T.BoxGeometry(size.x,size.y,size.z).translate(center.x,center.y,center.z),m=new T.MeshBasicMaterial();return placements.map(p=>{const o=new T.Mesh(g,m);o.name='Selection bounds';o.matrixAutoUpdate=false;o.matrix.copy(p.matrix);o.visible=false;o.userData.kind=kind;o.userData.pick=p.id;parent.add(o);return o})}
function* repeatExactSteps(root,placements,parent,kind){root.updateMatrixWorld(true);let meshes=[];root.traverse(o=>{if(o.isMesh&&o.visible)meshes.push(o)});let hits=[];
 for(let m of meshes){for(let p=m;p;p=p.parent)if(!p.visible){m=null;break}if(!m)continue;
  let parts=[];if(m.isInstancedMesh){for(let i=0;i<m.count;i++){let mx=new T.Matrix4();m.getMatrixAt(i,mx);parts.push(m.matrixWorld.clone().multiply(mx))}}else parts=[m.matrixWorld.clone()];
  const trans=(Array.isArray(m.material)?m.material:[m.material]).some(a=>a.transparent||a.transmission>0||a.opacity<1);
  let mesh=new T.InstancedMesh(m.geometry,m.material,placements.length*parts.length),lookup=[],sort=[];let index=0;
  for(let j=0;j<placements.length;j++)for(let k=0;k<parts.length;k++){
   // The seat guide under an occupied vial is hidden by that vial and compartment.
   // Retain the exact seat geometry in empty shelf slots and in every inspected box.
   if(kind==='box'&&m.name==='81 curved lower vial-centering seats'&&parts.length===81&&data.boxes[placements[j].id]?.slots[rows[Math.floor(k/9)]+String(k%9+1)])continue;
   const mx=placements[j].matrix.clone().multiply(parts[k]);mesh.setMatrixAt(index++,mx);lookup.push(placements[j].id);if(trans)sort.push({matrix:mx,id:placements[j].id,depth:0});if(index%2048===0)yield;
  }mesh.count=index;
  mesh.name=m.name;mesh.renderOrder=m.renderOrder;mesh.instanceMatrix.needsUpdate=true;mesh.computeBoundingSphere();mesh.userData.lookup=lookup;mesh.userData.kind=kind;if(trans)mesh.userData.sortedInstances=sort;parent.add(mesh);hits.push(mesh);yield

 }
 return hits
}
function repeatExact(...args){const iter=repeatExactSteps(...args);let result;do{result=iter.next()}while(!result.done);return result.value}
function floorSeat(box){box.updateMatrixWorld(true);let floorMesh;box.traverse(o=>{if(o.isMesh&&/white molded base plate/i.test(o.name))floorMesh=o});if(!floorMesh)throw Error('Exact box floor not found');return new T.Box3().setFromObject(floorMesh).max.y+.00018}
function matrix(x,y,z,scale=1){return new T.Matrix4().compose(new T.Vector3(x,y,z),new T.Quaternion(),new T.Vector3(scale,scale,scale))}
function makePaxAssembly(kind='pax'){
 const group=new T.Group();group.name='PAXgene tube rack';
 const rack=createTubeRack(T),tube=createPaxgeneTube(T,{filled:true});group.add(rack);
 const rb=bounds(rack),tb=bounds(tube),center=tb.getCenter(new T.Vector3()),sx=205/209,sz=98/99,small=[];
 for(const z of [-36,0,36])for(const x of [-90.6,-54.4,-18.1,18.1,54.4,90.6])small.push({x:x*.001*sx,z:z*.001*sz,r:.0085});
 const assigned=data.paxgene.map((x,index)=>({...x,index})).filter(x=>x.location==='-80_TUBERACK');if(assigned.length!==16)throw Error('Rack assignment mismatch');
 const bottomY=rb.min.y+.0015,topY=bottomY+tb.max.y-tb.min.y;
 const map=small.map((h,i)=>({...h,slot:'ABC'[Math.floor(i/6)]+String(i%6+1),record:assigned[i]??null,topY}));
 const placements=map.filter(h=>h.record).map(h=>({id:h.record.index,matrix:matrix(h.x-center.x,bottomY-tb.min.y,h.z-center.z)}));
 const hits=repeatExact(tube,placements,group,kind);
 if(kind==='rack')rack.traverse(o=>{if(o.isMesh){o.userData.kind='rack';o.userData.pick=0;hits.push(o)}});
 const picks=pickMeshes(tube,placements,group,kind);return {group,hits,map,rb,picks}
}
function* makeShelfSteps(){stock=new T.Group();stock.name='Proposed 2nd shelf box arrangement';stock.visible=false;freezer.add(stock);yield;
 const template=createCryobox(T,{lidOpen:false}),b=bounds(template),size=b.getSize(new T.Vector3());if(Math.abs(size.x-.133)>.012)throw Error('Cryobox scale outside verified model');const cx=(b.min.x+b.max.x)/2,cz=(b.min.z+b.max.z)/2;
 yield;const templateBottom=b.min.y;let placements=data.boxes.map((b,i)=>{let x=(colFor(b)-2)*.14,z=.17-rowFor(b)*.14,y=1.17;let p={matrix:matrix(x-cx,y-templateBottom,z-cz),id:i};let text=label(short(b)+' • '+Object.keys(b.slots).length,.095,.023);text.position.set(x,y+.055,z);stock.add(text);return p});
 yield;stock.userData.hits=yield* repeatExactSteps(template,placements,stock,'box');stock.userData.pickTargets=pickMeshes(template,placements,stock,'box');yield;
 // Exact visible V28 cap surfaces through closed lids. Full vial bodies are rendered when box opens.
 const vial=createCryovial(T,{capColor:0xf0c32c,filled:true,plasmaAppearance:'clear'}),vb=bounds(vial),vc=vb.getCenter(new T.Vector3()),seat=floorSeat(template),pitch=.124/9;
 const capVial=createCryovial(T,{capColor:0xf0c32c,filled:true,plasmaAppearance:'clear'});let capCount=0;
 capVial.traverse(o=>{if(!o.isMesh)return;const colors=(Array.isArray(o.material)?o.material:[o.material]).map(m=>m.color?.getHexString());o.visible=/cap|knurl|closure/i.test(o.name)||colors.includes('f0c32c');if(o.visible)capCount++});if(!capCount)throw Error('V28 cap geometry missing');
 optimizeRepeatedCapRibs(capVial);yield;let caps=[];for(let i=0;i<data.boxes.length;i++){const bb=data.boxes[i],x=(colFor(bb)-2)*.14-cx,z=.17-rowFor(bb)*.14-cz,y=1.17-b.min.y;
 for(let coord of Object.keys(bb.slots)){let row=rows.indexOf(coord[0]),col=Number(coord.slice(1))-1;caps.push({matrix:matrix(x+(col-4)*pitch-vc.x,y+seat-vb.min.y,z+(row-4)*pitch-vc.z),id:i})}}
 yield;stock.userData.hits.push(...(yield* repeatExactSteps(capVial,caps,stock,'box')));seatMetrics={floorY:+seat.toFixed(4),topY:+(seat+vb.max.y-vb.min.y).toFixed(4),diameter:+vb.getSize(new T.Vector3()).x.toFixed(4),shelfOccupied:caps.length,capMeshes:capCount};
 if(seatMetrics.topY>.053||.01075>pitch-.0019||.0135>pitch)throw Error('Vial exceeds physical cryobox dimensions: '+JSON.stringify(seatMetrics));yield;const pax=makePaxAssembly('rack');pax.group.name='PAXgene rack on Shelf 2';const rackPick=pickMeshes(pax.group,[{matrix:matrix(0,0,0),id:0}],pax.group,'rack');pax.group.position.set(.21,1.17-pax.rb.min.y,-.25);stock.add(pax.group);stock.userData.hits.push(...pax.hits);stock.userData.pickTargets.push(...pax.picks,...rackPick);stock.userData.rackOnShelf2=true;stock.userData.rackTubeCount=16;if(stock)stock.visible=false;
}

function prepare(cb){if(disposed)return;if(stockReady){cb?.();return}if(cb)waiters.push(cb);if(!stockTask)stockTask=makeShelfSteps();pump()}
function pump(){if(disposed||stockReady||idle)return;const run=deadline=>{idle=0;if(disposed)return;if(document.hidden){return}const start=performance.now();try{let r;do{r=stockTask.next();if(r.done){stockReady=true;stockTask=null;for(const cb of waiters.splice(0))cb();return}}while(performance.now()-start<8&&deadline.timeRemaining()>2);pump()}catch(e){waiters=[];console.warn('Shelf 2 model unavailable',e.message)}};
 idle=typeof requestIdleCallback==='function'?requestIdleCallback(run,{timeout:100}):setTimeout(()=>run({timeRemaining:()=>8}),16)}
const resume=()=>{if(!document.hidden&&stockTask)pump()};document.addEventListener('visibilitychange',resume);
function show(v){if(!stockReady)return;stock.visible=v;if(!v)setShelfMoving(false);render()}
function pick(ray){if(!stockReady||!stock.visible)return null;stock.updateWorldMatrix(true,true);const hit=ray.intersectObjects(stock.userData.pickTargets,false)[0];if(!hit)return null;return {kind:hit.object.userData.kind,id:hit.object.userData.pick}}
function dispose(){disposed=true;document.removeEventListener('visibilitychange',resume);if(idle){if(typeof cancelIdleCallback==='function')cancelIdleCallback(idle);else clearTimeout(idle)}if(stock){const g=new Set(),m=new Set();stock.traverse(o=>{if(o.isMesh){g.add(o.geometry);for(const a of [].concat(o.material))m.add(a);if(o.isInstancedMesh)o.dispose()}});for(const x of stock.userData.motionMeshes||[])if(x.compact){g.add(x.compact);g.add(x.exact)};for(const x of g)x?.dispose();for(const x of m)x?.dispose();stock.removeFromParent()}waiters=[]}
return {prepare,show,pick,sort:sortTransparentInstances,moving:setShelfMoving,dispose,get ready(){return stockReady},get group(){return stock},get metrics(){return seatMetrics},get data(){return data},get movingNow(){return shelfMoving}}
}
