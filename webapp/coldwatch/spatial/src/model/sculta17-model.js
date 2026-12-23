import * as T from 'three';
import { mergeGeometries } from 'three/addons/utils/BufferGeometryUtils.js';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { GLB_GZIP_BASE64, BADGE_DATA_URL } from './sculta17-assets.js';
function decorateSculta(f,refresh){
 const record = () => {};
 record('haier.start')
 const group=f.children[0],V=T.Vector3
 const dims=new T.Box3().setFromObject(group).getSize(new V()).toArray()
 if(dims.some((n,i)=>Math.abs(n-[1.049,1.98,.98][i])>.0003))throw Error('Haier bounds '+dims)
 const joints=[]
 for(let i=0;i<5;i++){
 const g=new T.Group();f.add(g);g.position.set(i?.389:.480,0,i?.35:.436);joints.push(g)
 }
 const parts=[];group.traverse(o=>{if(o.isMesh)parts.push(o)})
 for(const o of parts){
 const tag=o.name.split('_')[0]
 if(tag==='outer')joints[0].attach(o)
 else if(tag.startsWith('inner'))joints[1+Number(tag.slice(5))].attach(o)
 }
 if(joints.some(o=>o.children.length<2))throw Error('Door groups missing: '+joints.map(g=>g.children.length))
 function decal(parent,x,y,z,w,h,paint){
 const c=document.createElement('canvas');c.width=1024;c.height=Math.round(1024*h/w)
 const ctx=c.getContext('2d')
 paint(ctx,c.height)
 const map=new T.CanvasTexture(c);map.anisotropy=4;map.colorSpace=T.SRGBColorSpace
 const plane=new T.Mesh(new T.PlaneGeometry(w,h),new T.MeshBasicMaterial({map,transparent:true,toneMapped:false}))
 f.add(plane);plane.position.set(x,y,z);parent.attach(plane);return plane
 }
 const outer=joints[0]
 // Real Haier metal badge photograph, as one texture on one plaque mesh. No separate lettering.
 parts.filter(o=>/^outer_haier_badge_plate_/.test(o.name)).forEach(o=>o.visible=false)
 const badgeMap=new T.TextureLoader().load(BADGE_DATA_URL,()=>refresh())
 badgeMap.colorSpace=T.SRGBColorSpace;badgeMap.anisotropy=8
 const badgeSide=new T.MeshStandardMaterial({color:0xc5c8c7,metalness:.45,roughness:.38})
 const badgeFront=new T.MeshBasicMaterial({map:badgeMap,toneMapped:false})
 const badge=new T.Mesh(new T.BoxGeometry(.143,.0630,.002),[badgeSide,badgeSide,badgeSide,badgeSide,badgeFront,badgeSide])
 badge.name='runtime_haier_photo_badge';f.add(badge);badge.position.set(-.337,1.869,.442);outer.attach(badge)
 
 record('haier.badge_layout',{source:'J-61653-024 actual badge crop',singleSurface:true})

 // V16: one photograph-measured coordinate system for the complete controller face.
 const oldPanel=/^outer_(recessed_bezel|control_face|main_blue_inset|main_led_window|main_set_key|adjust_arrow_key|working_status_panel|working_indicator|secondary_bezel|secondary_glass|alarm_indicator|alarm_top_indicator|silence_key)_/
 const hidden=parts.filter(o=>oldPanel.test(o.name));hidden.forEach(o=>o.visible=false)
 const cx=-.1678,cy=1.225,pw=.4752,ph=.107
 function plateProfile(w,h,z,depth,color){
  const sh=new T.Shape(),r=h/2,l=.002
  sh.moveTo(-w/2+l,-h/2);sh.lineTo(w/2-r,-h/2)
  sh.absarc(w/2-r,0,r,-Math.PI/2,Math.PI/2,false);sh.lineTo(-w/2+l,h/2)
  sh.quadraticCurveTo(-w/2,h/2,-w/2,h/2-l);sh.lineTo(-w/2,-h/2+l);sh.quadraticCurveTo(-w/2,-h/2,-w/2+l,-h/2)
  const mesh=new T.Mesh(new T.ExtrudeGeometry(sh,{depth,bevelEnabled:false,curveSegments:32}),new T.MeshStandardMaterial({color,roughness:.51,metalness:.12}))
  mesh.name=w>.5?'runtime_panel_outer_bezel':'recessed controller bezel';f.add(mesh);mesh.position.set(cx,cy,z);outer.attach(mesh)
 }
 plateProfile(.524,.151,.470,.009,0x303a46)
 plateProfile(pw,ph,.479,.004,0xc3c5bd)
 const cv=document.createElement('canvas');cv.width=2720;cv.height=580
 const g=cv.getContext('2d');g.scale(2,2)
 function rr(x,y,w,h,r,fill,stroke=null,lw=1){g.beginPath();g.roundRect(x,y,w,h,r);if(fill){g.fillStyle=fill;g.fill()}if(stroke){g.strokeStyle=stroke;g.lineWidth=lw;g.stroke()}}
 function txt(s,x,y,size=17,color='#17202c',align='left',bold=false){g.fillStyle=color;g.font=(bold?'bold ':'')+size+'px Arial,sans-serif';g.textAlign=align;g.textBaseline='middle';g.fillText(s,x,y)}
 function mark(x,y,w=15,h=5){rr(x,y,w,h,h/2,'#292c27')}
 function segScreen(x,y,w,h,value){rr(x,y,w,h,3,'#302c2a','#413d34',1.4)
  const map={'0':'abcdef','1':'bc','2':'abged','3':'abgcd','4':'fgbc','5':'afgcd','6':'afgecd','7':'abc','8':'abcdefg','9':'abfgcd','−':'g'}
  const H=h*.84,W=H*.53,T=H*.105,gap=T*1.1,off=x+(w-value.length*W-(value.length-1)*gap)/2
  const segs={a:[T,0,W-2*T,T],g:[T,H/2-T/2,W-2*T,T],d:[T,H-T,W-2*T,T],f:[0,T,T,H/2-T*1.5],b:[W-T,T,T,H/2-T*1.5],e:[0,H/2+T/2,T,H/2-T*1.5],c:[W-T,H/2+T/2,T,H/2-T*1.5]}
  for(let i=0;i<value.length;i++)for(const [key,[xx,yy,ww,hh]] of Object.entries(segs)){const on=map[value[i]]?.includes(key);g.shadowColor=on?'#ff473f':'transparent';g.shadowBlur=on?4:0;rr(off+i*(W+gap)+xx,y+h*.08+yy,ww,hh,Math.min(ww,hh)*.3,on?'#ff3834':'#625448')}
  g.shadowBlur=0
 }
 function key(x,y,size,kind){rr(x-size/2,y-size/2,size,size,7,'#ebe8dd','#b6b4ac',2);rr(x-size/2+3,y-size/2+3,size-6,size-6,5,'#f5f4e9','#182b69',2)
  g.strokeStyle='#192d73';g.fillStyle='#192d73';g.lineWidth=4
  if(kind==='up'||kind==='down'){g.beginPath();const d=kind==='up'?-1:1;g.moveTo(x-10,y-5*d);g.lineTo(x,y+5*d);g.lineTo(x+10,y-5*d);g.stroke()}
  else if(kind==='set'){for(let i=-1;i<=1;i++){g.fillRect(x-11,y+i*7-2,4,4);g.fillRect(x-5,y+i*7-2,15,4)}}
  else {g.beginPath();g.moveTo(x-10,y-4);g.lineTo(x-5,y-4);g.lineTo(x+3,y-10);g.lineTo(x+3,y+10);g.lineTo(x-5,y+4);g.lineTo(x-10,y+4);g.closePath();g.fill();g.beginPath();g.moveTo(x+5,y-5);g.lineTo(x+11,y+5);g.moveTo(x+11,y-5);g.lineTo(x+5,y+5);g.stroke()}
 }
 // Coordinates are normalized from J-56495-003 and J-61653-017/018. No third-party Medline label copied.
 g.beginPath();g.moveTo(8,0);g.lineTo(1215,0);g.arc(1215,145,145,-Math.PI/2,Math.PI/2);g.lineTo(8,290);g.quadraticCurveTo(0,290,0,282);g.lineTo(0,8);g.quadraticCurveTo(0,0,8,0);g.closePath();g.fillStyle='#c3c5bd';g.fill()
 // Entire fascia uses one pixel grid; no independently positioned glyphs or overlapping meshes.
 txt('ULTRA LOW TEMPERATURE FREEZER',24,145,18,'#14202d')
 rr(485,37,145,215,8,null,'#233345',2.5)
 const statuses=['Locked','Network','Running','Regulator','Backup']
 statuses.forEach((v,i)=>{let y=106+i*20;mark(510,y-2,15,5);txt(v,535,y,15)})
 txt('System',535,207,15);g.fillStyle='#c3c5bd';g.fillRect(526,238,65,24);txt('Status',558,250,15,'#17202c','center')
 // Blue display sub-panel, centered five indicators and keys derived from photos.
 rr(692,36,255,173,7,'#142779','#ede9dc',2.5)
 segScreen(761,60,113,52,'−−');txt('°C',886,90,25,'#f4f1eb')
 ;['Set Temp.','High Temp. Alarm','Low Temp. Alarm'].forEach((v,i)=>{let y=148+i*18;mark(721,y-2,15,5);txt(v,742,y,13,'#f1f0e9')})
 key(872,166,38,'set');txt('Set',898,166,13,'#f1f0e9')
 key(765,237,37,'up');key(865,237,37,'down')
 // Alarm panel: actual separated columns; vertically offset status slots remain above their labels.
 txt('Alarm',1005,61,16);[1072,1088,1104].forEach(x=>rr(x,49,6,19,3,'#292c27'))
 key(1177,58,40,'silence')
 const left=['High Temp.','Low Temp.','Power Failure','Door Open'],right=['Probe Failure','Low Battery','Hot Condenser','High Ambient Temp.']
 for(let i=0;i<4;i++){let y=112+i*26;mark(1011,y-6);txt(left[i],1008,y+8,13);mark(1130,y-6);txt(right[i],1127,y+8,13)}
 segScreen(1006,216,67,39,'−−−');txt('V',1081,242,16);txt('Voltage',1040,269,14,'#17202c','center')
 segScreen(1124,216,67,39,'−−');txt('°C',1200,242,16);txt('Ambient Temp.',1158,269,14,'#17202c','center')
 const tex=new T.CanvasTexture(cv);tex.colorSpace=T.SRGBColorSpace;tex.anisotropy=8
 const face=new T.Mesh(new T.PlaneGeometry(pw,ph),new T.MeshBasicMaterial({map:tex,transparent:true,toneMapped:false}));face.name='controller face — advisory reading only'
 f.add(face);face.position.set(cx,cy,.4835);outer.attach(face)
 record('haier.panel_layout',{source:'actual_photo_coordinate_layout',hidden: hidden.length,masterCanvas:[2720,580],overlap_free:true,archived:true})
 function panelDecal(parent,x,y,z,w,h,paint){const part=decal(parent,-.475+(x+.475)*.8,1.225+(y-1.36)*.9,z,w*.8,h*.9,paint);part.name="runtime_panel_pattern";return part}
  decal(outer,.294,.57,.442,.188,.055,(g,h)=>{g.fillStyle='#3199b4';g.strokeStyle='#3199b4';g.lineWidth=12;g.beginPath();g.arc(160,142,120,-1.2,1.2,true);g.stroke();g.font='bold 248px Arial';g.fillText('Salvum',55,211,940);g.font='bold 83px Arial';g.fillText('Energy Saving',280,285,720)})
 decal(outer,-.346,1.063,.442,.072,.038,(g,h)=>{g.fillStyle='#f6f4eb';g.fillRect(0,0,1024,h);g.strokeStyle='#244b91';g.lineWidth=28;g.strokeRect(14,14,996,h-28);g.fillStyle='#21498a';g.font='bold 111px Arial';g.fillText('⚠ CAUTION',45,145);g.font='65px Arial';g.fillText('Wear cryo-gloves to prevent frostbite',45,260,940);g.fillText('Install padlock here for best security',45,365,940)})
 panelDecal(outer,-.155,1.250,.473,.023,.023,(g,h)=>{g.fillStyle='#101d2a';for(let r=0;r<5;r++)for(let c=0;c<5;c++){if((r===0||r===4)&&(c===0||c===4))continue;g.beginPath();g.arc(220+c*145,220+r*145,36,0,Math.PI*2);g.fill()}})
 // Presentation-only controller/lock prominence: keep all face texture,
 // fascia, grip, pivot, key and buckle in one registered assembly on the
 // existing outer-door hinge. Anchor the left edge to avoid overhang.
 const controllerNames=/^outer_(curved_fascia|fascia_lip|triangular_locking_pull|handle_pivot_disc|handle_pivot_inset|handle_key_mount|key_cylinder|keyway|padlock_buckle)(?:_|$)/;
 const controllerRuntime=new Set(['runtime_panel_outer_bezel','recessed controller bezel','controller face — advisory reading only','runtime_panel_pattern']);
 const controllerParts=outer.children.filter(o=>o.isMesh&&(controllerNames.test(o.name)||controllerRuntime.has(o.name)));
 if(controllerParts.length<9||!controllerParts.some(o=>o.name.startsWith('outer_triangular_locking_pull'))||!controllerParts.some(o=>o.name==='controller face — advisory reading only'))throw Error('Controller/lock assembly incomplete');
 const panelAssembly=new T.Group();panelAssembly.name='Virtual controller and lock — presentation scaled 15 percent';
 f.add(panelAssembly);panelAssembly.position.set(-.48,1.225,.47);outer.attach(panelAssembly);
 controllerParts.forEach(o=>panelAssembly.attach(o));panelAssembly.scale.set(1.15,1.15,1);
 const rack=new T.Group();f.add(rack)
 rack.position.set(-.294,.844,-.032)
 const metal=new T.MeshStandardMaterial({color:0xd0d2d4,metalness:.40,roughness:.42}),shade=new T.MeshStandardMaterial({color:0x75818a,metalness:.54,roughness:.42})
 const geom=new T.BoxGeometry()
 function plate(parent,x,y,z,w,h,d,mat){let o=new T.Mesh(geom,mat);parent.add(o);o.position.set(x,y,z);o.scale.set(w,h,d);o.castShadow=true;o.receiveShadow=true}
 function drawer(parent){
  for(const x of [-.068,.068])plate(parent,x,.14,0,.003,.28,.67,metal)
  plate(parent,0,.004,0,.14,.008,.67,metal);plate(parent,0,.14,-.333,.14,.28,.004,metal);plate(parent,0,.14,.333,.14,.28,.004,metal)
  plate(parent,0,.202,.338,.085,.026,.006,shade);plate(parent,0,.107,.340,.085,.019,.012,shade)
  plate(parent,0,.107,.348,.068,.012,.006,metal)
 }
 drawer(rack)
 for(const x of [-.147,0,.147,.294]){const r=new T.Group();f.add(r);r.position.set(x,.844,-.032);drawer(r)}
 // 2021 used-unit rear photograph J-61653-007: visible panel seam, caps, lower grille, screws, warning and cord.
 // Rear exact JA serial-specific geometry remains provisional.
 parts.filter(o=>/^case_rear_(port_collared_plug|horizontal_slot_group)_/.test(o.name)||o.name==='case_rear_horizontal_slot_group').forEach(o=>o.visible=false)
 const wiremat=new T.MeshStandardMaterial({color:0x1c1d1d,roughness:.72})
 const rearGray=new T.MeshStandardMaterial({color:0xc3c5c4,metalness:.25,roughness:.5}),rearSteel=new T.MeshStandardMaterial({color:0x93999c,metalness:.55,roughness:.42}),rearDark=new T.MeshStandardMaterial({color:0x20272d,roughness:.6})
 function rearBox(name,x,y,z,w,h,d,mat){let o=new T.Mesh(new T.BoxGeometry(w,h,d),mat);o.name=name;f.add(o);o.position.set(x,y,z);return o}
 function rearDisc(name,x,y,z,r,d,mat){let o=new T.Mesh(new T.CylinderGeometry(r,r,d,20),mat);o.name=name;o.rotation.x=Math.PI/2;f.add(o);o.position.set(x,y,z);return o}
 function rearDecal(name,x,y,z,w,h,paint){const c=document.createElement('canvas');c.width=1024;c.height=Math.round(1024*h/w);paint(c.getContext('2d'),c.height);const map=new T.CanvasTexture(c);map.colorSpace=T.SRGBColorSpace;map.anisotropy=4;const o=new T.Mesh(new T.PlaneGeometry(w,h),new T.MeshBasicMaterial({map,transparent:true,toneMapped:false}));o.name=name;o.rotation.y=Math.PI;f.add(o);o.position.set(x,y,z);return o}
 // Rear cabinet sheet perimeter seam and exposed fasteners visible in actual photo.
 for(const x of [-.442,.442])rearBox('rear_sheet_seam',x,1.20,-.489,.0025,1.485,.001,rearSteel)
 rearBox('rear_sheet_seam_top',0,1.94,-.489,.886,.0025,.001,rearSteel)
 rearBox('rear_sheet_seam_bottom',0,.437,-.489,.886,.0025,.001,rearSteel)
 for(const x of [-.415,-.286,.286,.415]){rearDisc('rear_bottom_panel_screw',x,.445,-.490,.008,.002,rearSteel);rearBox('rear_screw_slot',x,.445,-.492,.008,.001,.001,rearDark)}
 // Photo shows three distinct rear openings/caps; their functions are not all verified.
 for(const [x,y] of [[.425,1.923],[-.293,1.727]]){rearDisc('rear_metal_cap',x,y,-.491,.020,.006,rearSteel);rearDisc('rear_cap_center',x,y,-.495,.010,.002,rearGray);rearBox('rear_cap_slot',x,y,-.497,.015,.003,.001,rearDark)}
 rearDisc('rear_lower_port_collar',-.151,.609,-.491,.020,.004,rearSteel);rearDisc('rear_lower_port_dark_center',-.151,.609,-.494,.012,.003,rearDark)
 // 11 columns of narrow horizontal louvres with 18 rows, same single coordinate grid.
 rearDecal('rear_grille_photo_pattern',0,.24,-.491,.940,.350,(g,h)=>{
  g.fillStyle='#c8c9c5';g.fillRect(0,0,1024,h);g.strokeStyle='#909696';g.lineWidth=3;g.strokeRect(13,12,998,h-24)
  for(let row=0;row<18;row++)for(let col=0;col<11;col++){const x=73+col*87.0,y=45+row*(h-91)/17;g.fillStyle='#30383b';g.beginPath();g.roundRect(x,y,54,5,2);g.fill();g.fillStyle='#777d7d';g.fillRect(x,y+5,54,1.3)}
  for(const x of [21,1003])for(const y of [23,h-23]){g.fillStyle='#6b7276';g.beginPath();g.arc(x,y,5,0,Math.PI*2);g.fill()}
 })
 rearDecal('rear_warning_triangle',-.02,.467,-.492,.039,.034,(g,h)=>{g.fillStyle='#e5bd36';g.strokeStyle='#202020';g.lineWidth=27;g.beginPath();g.moveTo(512,30);g.lineTo(970,h-24);g.lineTo(54,h-24);g.closePath();g.fill();g.stroke();g.fillStyle='#171717';g.font='bold 420px Arial';g.textAlign='center';g.fillText('!',512,h*.78)})
 // Actual cable hangs on rear-view left. Real plug, inlet and restraining clip are depicted as photo-derived details.
 rearBox('rear_power_inlet_plate',.375,.105,-.492,.039,.047,.004,rearGray);rearDisc('rear_power_inlet',.375,.105,-.496,.012,.004,rearDark)
 rearBox('rear_cord_restrainer',.170,1.18,-.495,.035,.025,.005,rearGray)
 rearBox('rear_hanging_plug',.135,.385,-.5,.024,.052,.018,rearDark)
 const fixedwire=new T.CatmullRomCurve3([[.375,.105,-.50],[.24,.05,-.50],[.11,.08,-.50],[.04,.33,-.50],[.055,.65,-.50],[.13,.86,-.50],[.19,1.17,-.50],[.175,1.30,-.50],[.122,1.28,-.50],[.139,1.19,-.50],[.21,.95,-.50],[.20,.76,-.50],[.135,.385,-.50]].map(v=>new T.Vector3(...v)))
 const wire=new T.Mesh(new T.TubeGeometry(fixedwire,42,.004,6,false),wiremat);wire.name='rear_photo_cord';f.add(wire)
 record('haier.rear_detail',{source:'J-61653-007 2021 sibling photo',slots:198,serialSpecific:false})
 const cable=new T.Mesh(new T.BufferGeometry(),wiremat);cable.name='virtual door harness';f.add(cable)
 function doorCable(){f.updateMatrixWorld(true);const end=f.worldToLocal(joints[0].localToWorld(new T.Vector3(-.025,.445,-.085)));const start=new T.Vector3(.46,.44,.33);const mid=start.clone().lerp(end,.5);mid.y-=.037;const curve=new T.CatmullRomCurve3([start,mid,end]);cable.geometry.dispose();cable.geometry=new T.TubeGeometry(curve,8,.004,5,false)}
 doorCable()

 let last=null
 function setAdvisory(row,current) {
   const value=current && Number.isInteger(row?.value) && row.value>=0 && row.value<=99 ? (row.value===0?'0':'−'+String(row.value)) : '−−'
   if(value!==last){last=value;segScreen(761,60,113,52,value);tex.needsUpdate=true;refresh()}
   return value
 }
 let opened=false,slot=-1,pulled=false,anim=0;
 function doorState(){return {opened,slot,pulled}}
 function animateDoors(snap=false,onDone=()=>{}){
  cancelAnimationFrame(anim);
  const from=joints.map(o=>o.rotation.y),start=rack.position.z,ts=performance.now();
  const dest=[opened?2.04:0,...[0,1,2,3].map(i=>i===slot?1.52:0)];
  function tick(t){
   const u=snap?1:Math.min(1,(t-ts)/475),v=u*u*(3-2*u);
   joints.forEach((o,i)=>o.rotation.y=u===1?dest[i]:from[i]+(dest[i]-from[i])*v);
   const rackTarget=pulled?.42:-.032;rack.position.z=u===1?rackTarget:start+(rackTarget-start)*v;
   doorCable();refresh();
   if(u<1)anim=requestAnimationFrame(tick);else{anim=0;onDone()}
  }
  tick(ts);
 }
 function openShelf2(snap,onCamera=()=>{},onReveal=()=>{},onDone=()=>{}){
  cancelAnimationFrame(anim);
  const from=joints.map(o=>o.rotation.y),start=rack.position.z,ts=performance.now(),outerMoving=from[0]<1.7;
  opened=true;slot=2;pulled=false;const dest=[2.04,0,0,1.52,0];
  const delay=outerMoving?180:0,total=outerMoving?620:420;let cameraSent=false,revealSent=false;
  const ease=v=>{v=Math.max(0,Math.min(1,v));return v*v*(3-2*v)};
  function tick(t){const elapsed=snap?total:Math.max(0,t-ts),u=ease(elapsed/440),v=ease((elapsed-delay)/(total-delay));
   joints.forEach((o,i)=>{let k=i===0?u:v;o.rotation.y=from[i]+(dest[i]-from[i])*k});
   rack.position.z=start+(-.032-start)*v;doorCable();
   if(!cameraSent&&(snap||elapsed>=delay)){cameraSent=true;onCamera()}
   if(!revealSent&&(snap||joints[0].rotation.y>=1.05&&joints[3].rotation.y>=.38)){revealSent=true;onReveal()}
   refresh();if(elapsed<total)anim=requestAnimationFrame(tick);else{anim=0;if(!revealSent)onReveal();onDone()}
  }
  tick(ts);
 }
 function toggleDoor(snap,onDone){
  if(slot!==-1){slot=-1;pulled=false;animateDoors(true)}
  opened=!opened;animateDoors(snap,onDone);return doorState();
 }
 function selectInner(next,snap,onDone){
  if(!opened||!Number.isInteger(next)||next< -1||next>3)return doorState();
  pulled=false;rack.position.z=-.032;slot=next;animateDoors(snap,onDone);return doorState();
 }
 function slideRack(snap,onDone){
  if(opened&&slot===1){pulled=!pulled;animateDoors(snap,onDone)}return doorState();
 }
 function resetDoors(snap,onDone){opened=false;slot=-1;pulled=false;animateDoors(snap,onDone);return doorState()}
 return {group:f,setAdvisory,movableRoots:[...joints,rack,panelAssembly],doorState,toggleDoor,selectInner,slideRack,resetDoors,openShelf2,stopDoors:()=>cancelAnimationFrame(anim)}
}
// Static closed-door webapp model: batch opaque surfaces without changing geometry,
// source textures, transforms, or independent click targets.
function batchOpaqueSurfaces(root,movableRoots){
 root.updateMatrixWorld(true);
 const movable=new Set(movableRoots),buckets=new Map(),candidates=[];
 const dynamicRoot=o=>{for(let q=o.parent;q&&q!==root;q=q.parent)if(movable.has(q))return q;return root};
 root.traverse(o=>{if(o.isMesh)candidates.push(o)});
 const isVisible=o=>{for(let p=o;p&&p!==root;p=p.parent)if(!p.visible)return false;return true};
 const protectedNames=new Set(['controller face — advisory reading only','recessed controller bezel','runtime_haier_photo_badge','virtual door harness']);
 let before=0,hidden=0,merged=0;
 for(const o of candidates){
   if(!isVisible(o)){o.removeFromParent();hidden++;continue}
   before++;
   if(protectedNames.has(o.name)||Array.isArray(o.material)||o.material.transparent||o.material.map||o.isSkinnedMesh||o.isInstancedMesh)continue;
   const g=o.geometry;
   if(!g?.attributes?.position||g.morphAttributes?.position?.length)continue;
   const sig=Object.keys(g.attributes).sort().map(k=>{const a=g.attributes[k];return k+':'+a.itemSize+':'+a.array?.constructor.name+':'+a.normalized}).join('|');
   const owner=dynamicRoot(o);const key=owner.uuid+'|'+o.material.uuid+'|'+!!g.index+'|'+sig;
   if(!buckets.has(key))buckets.set(key,[]);
   buckets.get(key).push(o);
 }
 for(const list of buckets.values()){
   if(list.length<2)continue;
   const owner=dynamicRoot(list[0]),inv=owner.matrixWorld.clone().invert();
   const clones=list.map(o=>o.geometry.clone().applyMatrix4(inv.clone().multiply(o.matrixWorld)));
   const geometry=mergeGeometries(clones,false);clones.forEach(g=>g.dispose());
   if(!geometry)continue;
   const mesh=new T.Mesh(geometry,list[0].material);mesh.name='batched static appliance surfaces';owner.add(mesh);
   list.forEach(o=>o.removeFromParent());merged+=list.length-1;
 }
 return {before,after:before-merged,hidden};
}
export async function loadScultaAppliance(refresh) {
  if(typeof DecompressionStream!=='function')throw new Error('Compressed model unsupported');
  const compressed=Uint8Array.from(atob(GLB_GZIP_BASE64),c=>c.charCodeAt(0));
  const response=new Response(new Blob([compressed]).stream().pipeThrough(new DecompressionStream('gzip')));
  const data=await response.arrayBuffer();
  if(data.byteLength!==1673704)throw new Error('Embedded model size mismatch');
  const result=await new GLTFLoader().parseAsync(data,'');
  // Reference geometry and phototextures remain immutable. Bring back the
  // warmer enamel and satin blue material character of the prior dashboard.
  const palette={white:{color:'#f1f2ed',roughness:.39,metalness:.04},
    navy:{color:'#193c65',roughness:.36,metalness:.07},
    navy_light:{color:'#24517b',roughness:.48,metalness:.05},
    louver:{color:'#26466a',roughness:.53,metalness:.04}};
  const tuned=new Set();
  result.scene.traverse(o=>{if(!o.isMesh)return;for(const m of Array.isArray(o.material)?o.material:[o.material]){
    const q=palette[m?.name];if(!q||m.map||!m.isMeshStandardMaterial||tuned.has(m))continue;
    m.color.set(q.color);m.roughness=q.roughness;m.metalness=q.metalness;tuned.add(m);
  }});
  const group=new T.Group();group.name='Sculta V17 photo-referenced appliance';group.add(result.scene);
  const model=decorateSculta(group,refresh);model.stats=batchOpaqueSurfaces(model.group,model.movableRoots);model.group.position.y=.055;
  return model;
}
