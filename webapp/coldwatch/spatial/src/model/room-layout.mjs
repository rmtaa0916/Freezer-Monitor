import * as T from 'three';
// Illustrative scene boundaries, not measurements of the actual facility.
export const ROOM_BOUNDS=Object.freeze({left:-3.5,right:3.5,floor:.055,top:3.155,rear:-1.45,returnEnd:2.35,front:4.6});
export const MANUFACTURER_LAYOUT=Object.freeze({
 workstation:{position:[-2.12,.055,-.98],size:[1.2,.85,.75],rotationY:0},
 'service-door':{position:[1.86,.055,-1.45],size:[1.02,2.163,.155],frameDepth:.06,rotationY:0},
 'observation-window':{position:[-3.5,1.76,.23],size:[1.5,1,.06],rotationY:Math.PI/2},
 'linear-light':{positions:[[-2.45,3.06465,-.72],[1.65,3.06465,-.72]],size:[1.2192,.1143,.6096],housingWidth:.568325,housingLength:1.2192,rotationY:0}
});
export const ARCHITECTURE_TARGETS=['washable rear wall','washable side return','rear coved skirting'];
function range(a,b){if(!(b>a))throw Error('room cutout inverted');return [a,b]}
export function roomPlan(){
 const b=ROOM_BOUNDS,d=MANUFACTURER_LAYOUT['service-door'],w=MANUFACTURER_LAYOUT['observation-window'],l=MANUFACTURER_LAYOUT['linear-light'];
 const d0=d.position[0]-d.size[0]/2,d1=d.position[0]+d.size[0]/2,dh=d.position[1]+d.size[1];
 const w0=w.position[2]-w.size[0]/2,w1=w.position[2]+w.size[0]/2,wy0=w.position[1]-w.size[1]/2,wy1=w.position[1]+w.size[1]/2;
 const rear=[{h:range(b.left,d0),v:range(b.floor,b.top)},{h:range(d1,b.right),v:range(b.floor,b.top)},{h:range(d0,d1),v:range(dh,b.top)}];
 const side=[{h:range(b.rear,w0),v:range(b.floor,b.top)},{h:range(w1,b.returnEnd),v:range(b.floor,b.top)},{h:range(w0,w1),v:range(b.floor,wy0)},{h:range(w0,w1),v:range(wy1,b.top)}];
 const skirting=[range(b.left,d0),range(d1,b.right)];const ceilingY=l.positions[0][1]-l.size[1]/2+.003;
 // Remove only measured nominal housing width from the illustrative ceiling plane; the flange overlaps.
 const z0=l.positions[0][2]-l.housingWidth/2,z1=l.positions[0][2]+l.housingWidth/2;
 const ceiling=[{h:range(b.left,b.right),v:range(b.rear,z0)},{h:range(b.left,b.right),v:range(z1,b.returnEnd)}];
 let x=b.left;
 for(const pos of [...l.positions].sort((a,c)=>a[0]-c[0])){const a=pos[0]-l.housingLength/2,c=pos[0]+l.housingLength/2;ceiling.push({h:range(x,a),v:range(z0,z1)});x=c}
 ceiling.push({h:range(x,b.right),v:range(z0,z1)});
 return {rear,side,skirting,ceiling,ceilingY,door:{x:[d0,d1],y:[b.floor,dh]},window:{z:[w0,w1],y:[wy0,wy1]}};
}
export function assembleRoomArchitecture(room){
 const p=roomPlan(),b=ROOM_BOUNDS,g=new T.Group();g.name='Illustrative catalog-sized architectural apertures';
 const rearOriginal=room.getObjectByName('washable rear wall'),sideOriginal=room.getObjectByName('washable side return'),floorTrim=room.getObjectByName('rear coved skirting');
 if(!rearOriginal?.isMesh||!sideOriginal?.isMesh||!floorTrim?.isMesh)throw Error('Original room walls missing');
 const rearMat=rearOriginal.material.clone(),sideMat=sideOriginal.material.clone(),trimMat=floorTrim.material.clone();
 const plane=(r,side)=>{const [a,c]=r.h,[y0,y1]=r.v;const geometry=new T.PlaneGeometry(c-a,y1-y0),m=new T.Mesh(geometry,side?sideMat:rearMat);m.name=side?'side wall cutout segment':'rear wall cutout segment';m.position.set(side?b.left:(a+c)/2,(y0+y1)/2,side?(a+c)/2:b.rear);if(side)m.rotation.y=Math.PI/2;m.updateMatrix();const pos=geometry.attributes.position,uv=geometry.attributes.uv,v=new T.Vector3;for(let i=0;i<pos.count;i++){v.fromBufferAttribute(pos,i).applyMatrix4(m.matrix);uv.setXY(i,side?(b.returnEnd-v.z)/(b.returnEnd-b.rear):(v.x-b.left)/(b.right-b.left),(v.y-b.floor)/(b.top-b.floor));}uv.needsUpdate=true;m.receiveShadow=true;g.add(m)};
 p.rear.forEach(r=>plane(r,false));p.side.forEach(r=>plane(r,true));
 for(const [a,c] of p.skirting){const m=new T.Mesh(new T.BoxGeometry(c-a,.12,.035),trimMat);m.name='rear skirting cutout segment';m.position.set((a+c)/2,.115,-1.42);m.receiveShadow=true;g.add(m)}
 const ceilingMat=new T.MeshStandardMaterial({color:'#e8e9e4',roughness:.87,metalness:0,side:T.FrontSide});
 for(const r of p.ceiling){const [a,c]=r.h,[z0,z1]=r.v;const m=new T.Mesh(new T.PlaneGeometry(c-a,z1-z0),ceilingMat);m.rotation.x=Math.PI/2;m.position.set((a+c)/2,p.ceilingY,(z0+z1)/2);m.name='recessed housing ceiling segment';g.add(m)}
 return g;
}
