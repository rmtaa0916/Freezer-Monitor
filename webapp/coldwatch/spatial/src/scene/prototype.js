import * as THREE from 'three';
import { RoundedBoxGeometry } from 'three/addons/geometries/RoundedBoxGeometry.js';

// Original procedural concept, not a measured site, CAD model or camera calibration.
export const PROTOTYPE_LABEL='Conceptual layout — equipment and placement are illustrative';
export const FOCUS_VIEWS=Object.freeze({
 room:{label:'Room context',position:[4.3,3.5,6.9],target:[.15,1.05,.0],fov:44,workspace:'overview'},
 freezer:{label:'Freezer exterior',position:[2.05,1.95,3.85],target:[0,1.06,.33],fov:36,workspace:'inspect'},
 camera:{label:'Camera concept',position:[3.8,2.45,4.6],target:[1.35,1.43,1.4],fov:35,workspace:'inspect'},
 display:{label:'Display observation',position:[1.1,1.95,3.2],target:[.24,1.45,.55],fov:32,workspace:'telemetry'}
});
export const FOCUS_BY_WORKSPACE=Object.freeze({overview:'room',inspect:'freezer',telemetry:'display',alerts:'room',replay:'display'});
export function cameraPose(focus,aspect=1){
 const view=FOCUS_VIEWS[focus]||FOCUS_VIEWS.room;
 // At narrow aspect ratios, move out enough to retain horizontal context.
 const fit=Math.max(1,Math.min(1.65,1/Math.max(.6,aspect)));
 return {...view,position:view.position.map((v,i)=>view.target[i]+(v-view.target[i])*fit),target:[...view.target]};
}
export function motionSeconds(reduced){return reduced?0:.85;}
export function prototypeQuality({width,height,dpr=1,memory=4,recovery=false}){
 const pixels=Math.max(1,width*height);
 const cap=recovery?1:memory<=4?1.25:1.6;
 const ratio=Math.max(.75,Math.min(dpr,cap,Math.sqrt(2_000_000/pixels)));
 return {name:recovery?'recovery':memory<=4?'balanced':'high',pixelRatio:ratio,shadows:!recovery&&memory>4&&pixels<1_600_000};
}
export function makePrototypeAssets({shadows=false}={}){
 const mat=(color,roughness=.65,metalness=.05)=>new THREE.MeshStandardMaterial({color,roughness,metalness});
 const materials={floor:mat('#47575a',.85,.03),wall:mat('#859391',.87,.02),wallPanel:mat('#a5b0ac',.78,.02),base:mat('#28373c',.55,.15),trim:mat('#35484a',.48,.35),steel:mat('#a6b2b4',.37,.65),cabinet:mat('#d4ddda',.44,.18),door:mat('#e2e7e0',.48,.08),dark:mat('#14232a',.49,.08),glass:mat('#203740',.18,.35),light:new THREE.MeshBasicMaterial({color:'#e7f5e7'}),accent:mat('#426d6b',.55,.16)};
 const room=new THREE.Group();room.name='ROOM_ROOT';
 const freezer=new THREE.Group();freezer.name='FREEZER_ROOT';
 const camera=new THREE.Group();camera.name='CAMERA_ROOT';
 const solid=[];
 function mesh(parent,name,geometry,material,pos,hit=true){
  const o=new THREE.Mesh(geometry,material);o.name=name;o.position.set(...pos);o.castShadow=shadows&&hit;o.receiveShadow=shadows;parent.add(o);if(hit)solid.push(o);return o;
 }
 const box=(p,n,d,v,m,round=0,hit=true)=>mesh(p,n,round?new RoundedBoxGeometry(...d,2,round):new THREE.BoxGeometry(...d),m,v,hit);
 const cyl=(p,n,r1,r2,h,v,m,segments=24,hit=true)=>mesh(p,n,new THREE.CylinderGeometry(r1,r2,h,segments),m,v,hit);
 // Compact cutaway room; no simulated facility measurements.
 box(room,'FLOOR',[6.3,.12,5.1],[.15,-.08,.1],materials.floor,.035,false);
 box(room,'WALL_BACK',[6.3,2.75,.12],[.15,1.32,-2.38],materials.wall,.025,false);
 box(room,'wall return',[.12,2.75,3.9],[-2.94,1.32,-.48],materials.wall,.025,false);
 box(room,'back skirting',[6.15,.13,.05],[.15,.065,-2.28],materials.base,0,false);
 box(room,'side skirting',[.05,.13,3.85],[-2.85,.065,-.48],materials.base,0,false);
 for(let x=-2.5;x<3;x+=1.05)box(room,'wall panel seam',[.014,2.35,.014],[x,1.4,-2.308],materials.trim,0,false);
 // Floor seams and overhead strips are simple geometry; no animated particles.
 for(let x=-2.7;x<3.3;x+=1.05)box(room,'floor seam',[.012,.004,4.9],[x,-.017,.1],materials.trim,0,false);
 for(let z=-2.2;z<2.5;z+=1.05)box(room,'floor seam',[6.1,.004,.012],[.15,-.016,z],materials.trim,0,false);
 for(const x of [-1.55,1.65]){
  box(room,'wall light housing',[1.35,.12,.12],[x,2.46,-2.24],materials.base,.025,false);
  box(room,'light diffuser',[1.27,.065,.035],[x,2.46,-2.16],materials.light,.015,false);
 }
 box(room,'illustrative worktop',[1.3,.085,.63],[-1.75,.93,-1.55],materials.steel,.025,false);
 for(const x of [-2.25,-1.25])for(const z of [-1.77,-1.33])box(room,'worktop support',[.055,.87,.055],[x,.46,z],materials.trim,.009,false);
 box(room,'bench cabinet',[.48,.74,.5],[-1.88,.41,-1.55],materials.wallPanel,.025,false);
 box(room,'bench drawer',[.43,.18,.022],[-1.88,.64,-1.284],materials.door,.01,false);
 // External freezer only. Geometry intentionally approximates a generic upright ULT unit.
 box(freezer,'cabinet carcass',[1.05,1.91,.96],[0,1.005,0],materials.cabinet,.045);
 box(freezer,'FREEZER_DOOR',[.988,1.55,.085],[0,1.15,.50],materials.trim,.032);
 box(freezer,'door outer face',[.935,1.49,.055],[-.012,1.15,.548],materials.door,.032);
 box(freezer,'upper fascia',[.96,.30,.075],[0,1.79,.515],materials.cabinet,.025);
 box(freezer,'lower service housing',[.96,.30,.065],[0,.22,.52],materials.base,.023);
 box(freezer,'FREEZER_GRILLE',[.75,.19,.018],[-.055,.205,.566],materials.dark,.009);
 for(let i=0;i<8;i++)box(freezer,'vent louver',[.68,.009,.016],[-.055,.126+i*.022,.58],materials.steel,0,false);
 box(freezer,'control housing',[.365,.254,.08],[.29,1.72,.555],materials.trim,.023);
 box(freezer,'display bezel',[.315,.195,.025],[.29,1.72,.606],materials.dark,.012);
 box(freezer,'FREEZER_HANDLE',[.065,.66,.09],[.416,.94,.604],materials.steel,.022);
 for(const y of [.66,1.22])box(freezer,'handle bracket',[.08,.065,.10],[.41,y,.56],materials.trim,.012);
 for(const y of [.55,1.52])box(freezer,'illustrative hinge',[.055,.145,.08],[-.487,y,.525],materials.steel,.012);
 for(const x of [-.4,.4])for(const z of [-.36,.36]){
  cyl(freezer,'caster mount',.025,.025,.085,[x,.056,z],materials.steel,12);
  const wheel=cyl(freezer,'caster',.042,.042,.065,[x,.025,z],materials.dark,16);wheel.rotation.z=Math.PI/2;
 }
 // Conceptual camera pedestal and 360-style housing. No live camera pose/ROI claim.
 const stand=new THREE.Group();stand.name='camera pedestal';stand.position.set(1.65,0,1.32);room.add(stand);
 cyl(stand,'pedestal foot',.23,.26,.07,[0,.025,0],materials.base,32,false);
 cyl(stand,'pedestal pole',.035,.045,1.35,[0,.7,0],materials.steel,16,false);
 cyl(stand,'camera mount',.135,.135,.05,[0,1.4,0],materials.trim,24,false);
 camera.position.set(1.65,1.49,1.32);
 camera.lookAt(new THREE.Vector3(.29,1.72,.624));
 const body=mesh(camera,'camera shell',new THREE.SphereGeometry(.143,28,18),materials.door,[0,.04,0]);body.scale.set(.95,1.17,.95);
 const base=cyl(camera,'camera base',.118,.128,.075,[0,-.095,0],materials.cabinet,28);
 const lens=mesh(camera,'CAMERA_LENS',new THREE.SphereGeometry(.079,24,16),materials.dark,[0,.043,.116]);lens.scale.set(1,.92,.35);
 const optic=mesh(camera,'lens glass',new THREE.SphereGeometry(.037,20,12),materials.glass,[0,.043,.143]);optic.scale.z=.32;
 const target=new THREE.Object3D();target.name='OBSERVATION_TARGET';target.position.set(.29,1.72,.624);freezer.add(target);
 // Subtle contact pads help ground the objects even when shadows are disabled.
 for(const [name,x,z,sx,sz] of [['freezer contact',0,0,1.15,1.05],['camera contact',1.65,1.32,.55,.55]]){
  const pad=mesh(room,name,new THREE.PlaneGeometry(sx,sz),new THREE.MeshBasicMaterial({color:'#243438',transparent:true,opacity:.32,depthWrite:false}),[x,-.014,z],false);pad.rotation.x=-Math.PI/2;
 }
 return {room,freezer,camera,solid,materials};
}
export function assetSummary(roots){
 const names=[],geometry=new Set(),materials=new Set();let meshes=0,triangles=0;
 for(const root of roots)root.traverse(o=>{if(o.name)names.push(o.name);if(o.isMesh){meshes++;geometry.add(o.geometry);for(const m of Array.isArray(o.material)?o.material:[o.material])materials.add(m);triangles+=(o.geometry.index?.count||o.geometry.attributes.position.count)/3;}});
 return {names,meshes,triangles,geometries:geometry.size,materials:materials.size};
}
