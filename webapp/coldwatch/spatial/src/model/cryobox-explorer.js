import * as T from 'three';
const BOX=.126, HEIGHT=.048, STEP=.133, SLOT_STEP=.0126;
const COLORS={normal:0x439cbb,activated:0xd6a444,other:0x82a9a9};
export const SLOT_IDS=Object.freeze(Array.from({length:81},(_,i)=>String.fromCharCode(65+Math.floor(i/9))+String(i%9+1)));
export function virtualBoxLayout(normal=0,activated=0){
 const n=Math.min(20,Math.max(0,Math.trunc(Number(normal)||0))),a=Math.min(20-n,Math.max(0,Math.trunc(Number(activated)||0)));
 return [...Array.from({length:n},(_,i)=>({id:'NP-'+String(i+1).padStart(2,'0'),type:'normal',label:'Normal plasma '+(i+1)})),
 ...Array.from({length:a},(_,i)=>({id:'AP-'+String(i+1).padStart(2,'0'),type:'activated',label:'QFT-activated plasma '+(i+1)}))].map((box,i)=>({...box,x:(i%5-2)*STEP,z:.245-Math.floor(i/5)*STEP}));
}
export function createCryoboxExplorer(root,hinge,config={}){
 const boxes=virtualBoxLayout(config.normal,config.activated);
 root.updateMatrixWorld(true);
 const bounds=new T.Box3().setFromObject(hinge);
 if(bounds.isEmpty())throw Error('Missing virtual shelf bounds');
 const baseY=root.worldToLocal(new T.Vector3(bounds.min.x,bounds.min.y,bounds.min.z)).y+.022;
 const shelf=new T.Group();shelf.name='Illustrative cryobox layout — compartment 2';root.add(shelf);
 const bodyMat=new T.MeshStandardMaterial({color:0xffffff,roughness:.58,metalness:.02});
 const lidMat=new T.MeshStandardMaterial({color:0xffffff,roughness:.36,metalness:.03});
 const bodies=new T.InstancedMesh(new T.BoxGeometry(BOX,HEIGHT,BOX),bodyMat,boxes.length);
 const lids=new T.InstancedMesh(new T.BoxGeometry(BOX+.002,.009,BOX+.002),lidMat,boxes.length);
 bodies.name='virtual cryobox bodies';lids.name='virtual cryobox lids';shelf.add(bodies,lids);
 const mat=new T.Matrix4(), c=new T.Color(), zero=new T.Matrix4().makeScale(0,0,0);
 let selectedIndex=-1,lidOpen=false;
 function resetInstance(i,hidden=false){
  const box=boxes[i];if(!box)return;
  bodies.setMatrixAt(i,hidden?zero:mat.makeTranslation(box.x,baseY+HEIGHT/2,box.z));
  lids.setMatrixAt(i,hidden?zero:mat.makeTranslation(box.x,baseY+HEIGHT+.004,box.z));
  bodies.instanceMatrix.needsUpdate=lids.instanceMatrix.needsUpdate=true;
 }
 boxes.forEach((b,i)=>{resetInstance(i);bodies.setColorAt(i,c.setHex(COLORS[b.type]));lids.setColorAt(i,c.setHex(COLORS[b.type]).lerp(new T.Color(0xffffff),.55))});
 if(bodies.instanceColor)bodies.instanceColor.needsUpdate=true;if(lids.instanceColor)lids.instanceColor.needsUpdate=true;
 const inspect=new T.Group();inspect.name='Virtual cryobox inspection';inspect.position.set(-.13,baseY+.045,.66);root.add(inspect);
 const material=new T.MeshStandardMaterial({color:COLORS.normal,roughness:.53,metalness:0});
 const trayMaterial=new T.MeshStandardMaterial({color:0xe8eae3,roughness:.79});
 const add=(name,geom,material,x,y,z)=>{const m=new T.Mesh(geom,material);m.name=name;m.position.set(x,y,z);inspect.add(m);return m};
 add('box base',new T.BoxGeometry(BOX,.006,BOX),material,0,.003,0);
 for(const x of [-BOX/2+.002,BOX/2-.002])add('box wall',new T.BoxGeometry(.004,.038,BOX),material,x,.023,0);
 for(const z of [-BOX/2+.002,BOX/2-.002])add('box wall',new T.BoxGeometry(BOX,.038,.004),material,0,.023,z);
 add('9×9 grid floor',new T.BoxGeometry(.116,.007,.116),trayMaterial,0,.018,0);
 const wells=new T.InstancedMesh(new T.CylinderGeometry(.0047,.0047,.002,10),new T.MeshStandardMaterial({color:0xffffff,roughness:.7}),81);
 wells.name='selectable vial slots';inspect.add(wells);
 for(let i=0;i<81;i++){const x=(i%9-4)*SLOT_STEP,z=(Math.floor(i/9)-4)*SLOT_STEP;wells.setMatrixAt(i,mat.makeTranslation(x,.023,z));wells.setColorAt(i,c.setHex(0x263b43))}
 wells.instanceMatrix.needsUpdate=true;wells.instanceColor.needsUpdate=true;
 const lid=add('removable virtual cryobox lid',new T.BoxGeometry(BOX+.003,.009,BOX+.003),new T.MeshStandardMaterial({color:0xf0f3eb,roughness:.35}),0,.049,0);
 const setInspectionVisible=v=>{inspect.visible=v;inspect.traverse(o=>{if(o.isMesh)o.visible=v})};
 setInspectionVisible(false);
 function openBox(index){
  if(!Number.isInteger(index)||index<0||index>=boxes.length)return null;
  if(selectedIndex>=0)resetInstance(selectedIndex);
  selectedIndex=index;resetInstance(index,true);setInspectionVisible(true);
  material.color.setHex(COLORS[boxes[index].type]);setLid(false);setOccupancy([]);
  return boxes[index];
 }
 function setLid(open){
  if(selectedIndex<0)return false;
  lidOpen=Boolean(open);lid.position.set(lidOpen?.16:0,lidOpen?.008:.049,0);
  lid.rotation.set(0,0,0);wells.visible=lidOpen;return lidOpen;
 }
 function setOccupancy(entries){
  const used=new Set((entries??[]).map(e=>typeof e==='string'?e:e.slot).filter(x=>SLOT_IDS.includes(x)));
  for(let i=0;i<81;i++)wells.setColorAt(i,c.setHex(used.has(SLOT_IDS[i])?0xe7a657:0x263b43));
  wells.instanceColor.needsUpdate=true;
 }
 function returnBox(){
  if(selectedIndex>=0)resetInstance(selectedIndex);
  selectedIndex=-1;lidOpen=false;setInspectionVisible(false);
 }
 function focusPoint(kind){
  root.updateMatrixWorld(true);
  return kind==='box'&&selectedIndex>=0?inspect.getWorldPosition(new T.Vector3()).add(new T.Vector3(0,.027,0)):
   root.localToWorld(new T.Vector3(-.05,baseY+.07,.14));
 }
 function pick(raycaster,surfaces=[]){
  const list=[...new Set([...surfaces.filter(o=>o.visible),bodies,lids,...(selectedIndex>=0?inspect.children.filter(o=>o.visible):[])])];
  const hit=raycaster.intersectObjects(list,false)[0];
  if(!hit)return null;
  if((hit.object===bodies||hit.object===lids)&&Number.isInteger(hit.instanceId)&&hit.instanceId!==selectedIndex)return {kind:'box',index:hit.instanceId};
  if(hit.object===wells&&lidOpen&&Number.isInteger(hit.instanceId))return {kind:'slot',slot:SLOT_IDS[hit.instanceId]};
  return null;
 }
 return {boxes,baseY,openBox,setLid,setOccupancy,returnBox,focusPoint,pick,
  get selectedIndex(){return selectedIndex},get lidOpen(){return lidOpen}};
}
