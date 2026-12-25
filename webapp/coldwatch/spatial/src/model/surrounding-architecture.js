// Illustrative room and observation rig refinement. No new measurements, assets,
// network requests, lights, animation, or interaction destinations are implied.
// Call once after each existing group has been built and before action discovery.
function namedMesh(group,name){
 const o=group.getObjectByName(name);
 if(!o?.isMesh)throw new Error('Missing surrounding asset: '+name);
 return o;
}
function replaceGeometry(mesh,g){
 const old=mesh.geometry;mesh.geometry=g;old.dispose();
}
function roundExtrusion(T,w,h,d,r){
 const x=w/2,y=h/2,shape=new T.Shape(),q=Math.min(r,x,y)*.999;
 shape.moveTo(-x+q,-y);shape.lineTo(x-q,-y);
 shape.quadraticCurveTo(x,-y,x,-y+q);shape.lineTo(x,y-q);
 shape.quadraticCurveTo(x,y,x-q,y);shape.lineTo(-x+q,y);
 shape.quadraticCurveTo(-x,y,-x,y-q);shape.lineTo(-x,-y+q);
 shape.quadraticCurveTo(-x,-y,-x+q,-y);
 const g=new T.ExtrudeGeometry(shape,{depth:d,bevelEnabled:false,curveSegments:4,steps:1});
 g.translate(0,0,-d/2);
 // Preserve normalized front-face gradient coordinates from original BoxGeometry.
 const p=g.getAttribute('position'),uv=g.getAttribute('uv');
 for(let i=0;i<p.count;i++)uv.setXY(i,p.getX(i)/w+.5,p.getY(i)/h+.5);
 uv.needsUpdate=true;return g;
}
function lathe(T,profile,segments=24){
 return new T.LatheGeometry(profile.map(([radius,y])=>new T.Vector2(radius,y)),segments);
}
function detail(T,parent,name,g,m,position,rotation,action=false){
 const o=new T.Mesh(g,m);o.name=name;o.position.set(...position);
 if(rotation)o.rotation.set(...rotation);
 if(action)o.userData.hotspot='camera';
 parent.add(o);return o;
}
export function refineObservationRig(T,rig,makeSurface){
 if(rig.userData.surroundingRigRefined)return rig;
 const head=rig.getObjectByName('Camera concept');
 if(!head?.isGroup)throw new Error('Missing observation camera head');
 const shell=namedMesh(rig,'camera shell'),base=namedMesh(rig,'camera base'),
  joint=namedMesh(rig,'camera housing joint'),foot=namedMesh(rig,'pedestal foot'),
  collar=namedMesh(rig,'pedestal foot collar'),mount=namedMesh(rig,'camera mount'),
  pole=namedMesh(rig,'pedestal pole'),lens=namedMesh(rig,'CAMERA_LENS'),optic=namedMesh(rig,'lens glass');
 // Sculpt compact gimbal profiles in the existing approximate camera envelope.
 // Preserve all four operational mesh names and the original head transform.
 replaceGeometry(shell,lathe(T,[[0,-.134],[.065,-.134],[.094,-.117],[.111,-.066],
  [.118,.002],[.113,.068],[.091,.108],[.055,.129],[0,.137]]));shell.scale.set(1,1,1);
 replaceGeometry(base,lathe(T,[[0,-.033],[.105,-.033],[.110,-.026],[.110,-.011],
  [.106,.014],[.101,.032],[0,.033]]));
 replaceGeometry(joint,lathe(T,[[0,-.0045],[.096,-.0045],[.10,-.002],[.10,.0025],[.096,.0045],[0,.0045]]));
 replaceGeometry(foot,lathe(T,[[0,-.03],[.206,-.03],[.22,-.02],[.217,-.008],
  [.201,.022],[.19,.03],[0,.03]],32));
 replaceGeometry(collar,lathe(T,[[0,-.0325],[.052,-.0325],[.052,-.021],[.046,.026],[.043,.0325],[0,.0325]],20));
 replaceGeometry(mount,lathe(T,[[0,-.025],[.101,-.025],[.105,-.018],[.105,.017],[.101,.025],[0,.025]],24));
 // Nested lens bezel and optical retainer. New decorative surfaces route to the
 // existing camera action so raycasting cannot hide the original camera target.
 const graphite=makeSurface('#202b30',.48,.10),satin=makeSurface('#87989d',.34,.44);
 detail(T,head,'camera optical retainer',new T.TorusGeometry(.053,.0035,6,24),graphite,[0,.03,.117],null,true);
 detail(T,head,'camera lens bevel',new T.TorusGeometry(.034,.003,6,24),satin,[0,.03,.123],null,true);
 const sensor=new T.SphereGeometry(.007,10,6);
 const l=detail(T,head,'camera optical sensor left',sensor,graphite,[-.046,.064,.116],null,true);
 const r=detail(T,head,'camera optical sensor right',sensor,graphite,[.046,.064,.116],null,true);
 l.scale.z=r.scale.z=.33;
 // Mid-column telescopic clamp, shoulder and mount fastener (not a live device).
 detail(T,rig,'pedestal adjustment collar',lathe(T,[[0,-.024],[.037,-.024],[.039,-.012],
  [.039,.016],[.034,.024],[0,.024]],16),foot.material,[0,.84,0]);
 detail(T,rig,'pedestal clamp knob',new T.CylinderGeometry(.015,.015,.033,12),foot.material,[.041,.84,0],[0,0,Math.PI/2]);
 detail(T,rig,'camera mounting spacer',new T.CylinderGeometry(.045,.052,.024,16),pole.material,[0,1.285,0]);
 rig.userData.surroundingRigRefined=true;return rig;
}
export function refineRoomArchitecture(T,room){
 if(room.userData.surroundingArchitectureRefined)return room;
 const leaf=namedMesh(room,'rear service door'),frame=namedMesh(room,'rear service door frame'),
  windowFrame=namedMesh(room,'door observation panel frame'),glazing=namedMesh(room,'frosted door observation panel'),
  lever=namedMesh(room,'door lever'),kick=namedMesh(room,'door stainless kick plate'),
  sideFrame=namedMesh(room,'side observation frame'),sideGlass=namedMesh(room,'side observation glass');
 const lights=room.children.filter(o=>o.isMesh&&o.name==='linear light housing');
 const diffusers=room.children.filter(o=>o.isMesh&&o.name==='linear light diffuser');
 if(lights.length!==2||diffusers.length!==2)throw new Error('Missing paired architectural lights');
 // Refine the existing geometry in place. World position and material maps stay
 // unchanged, and the open-front cutaway is kept intact.
 for(const [m,w,h,d,r] of [[leaf,.83,2.02,.045,.008],[frame,.94,2.13,.055,.012],
   [windowFrame,.43,.58,.022,.016],[glazing,.37,.52,.016,.009],
   [lever,.13,.035,.05,.015],[kick,.72,.23,.012,.006]])replaceGeometry(m,roundExtrusion(T,w,h,d,r));
 const sg=roundExtrusion(T,1.88,1.06,.075,.012);sg.rotateY(Math.PI/2);replaceGeometry(sideFrame,sg);
 const gg=roundExtrusion(T,1.70,.89,.028,.009);gg.rotateY(Math.PI/2);replaceGeometry(sideGlass,gg);
 for(const m of lights)replaceGeometry(m,roundExtrusion(T,1.30,.098,.12,.024));
 for(const m of diffusers)replaceGeometry(m,roundExtrusion(T,1.23,.065,.025,.018));
 // Low-poly hinges and escutcheon inside the existing door's world envelope;
 // material cues add depth without new shadow passes or transparency.
 for(const y of [.39,1.77]){
  detail(T,room,'service door hinge leaf',roundExtrusion(T,.055,.12,.014,.004),frame.material,[2.253,y,-1.335]);
  detail(T,room,'service door hinge barrel',new T.CylinderGeometry(.013,.013,.10,12),kick.material,[2.278,y,-1.324]);
 }
 detail(T,room,'service lever mounting plate',roundExtrusion(T,.066,.145,.012,.012),frame.material,[1.565,1.06,-1.335]);
 for(const [x,y] of [[1.53,.18],[2.19,.18],[1.53,.36],[2.19,.36]])
  detail(T,room,'kick plate fixing',new T.CylinderGeometry(.008,.008,.004,10),frame.material,[x,y,-1.329],[Math.PI/2,0,0]);
 room.userData.surroundingArchitectureRefined=true;return room;
}
