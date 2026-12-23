import {RoundedBoxGeometry} from 'three/addons/geometries/RoundedBoxGeometry.js';
function canvasTexture(T,w,h,paint){
 if(typeof document==='undefined')return null;
 const canvas=document.createElement('canvas');canvas.width=w;canvas.height=h;const ctx=canvas.getContext('2d');if(!ctx)return null;
 paint(ctx,w,h);
 const tex=new T.CanvasTexture(canvas);if(T.SRGBColorSpace!==undefined)tex.colorSpace=T.SRGBColorSpace;tex.anisotropy=8;return tex;
}
export function createTubeRack(T,{color=0x111884}={}) {
 const g=new T.Group();g.name='28-well detachable centrifuge tube rack';
 const L=.205,W=.098,H=.058,t=.003;const mat=new T.MeshPhysicalMaterial({color,roughness:.24,metalness:0,clearcoat:.54,clearcoatRoughness:.14,ior:1.49,envMapIntensity:.48});
 const M=1e-3,sx=205/209,sz=98/99,small=[],large=[],pillars=[];
 for(const z of [-36,0,36])for(const x of [-90.6,-54.4,-18.1,18.1,54.4,90.6])small.push({x:x*M*sx,z:z*M*sz,r:.0085});
 for(const z of [-19.2,19.2])for(const x of [-72.6,-36.3,0,36.3,72.6])large.push({x:x*M*sx,z:z*M*sz,r:.015});
 for(const x of [-72.6,72.6])for(const z of [-41.6,41.6])pillars.push({x:x*M*sx,z:z*M*sz,r:.0032});
 function add(mesh,name){mesh.name=name;mesh.castShadow=true;mesh.receiveShadow=true;g.add(mesh);return mesh;}
 function outline(){const a=L/2,b=W/2,r=.002,s=new T.Shape();s.moveTo(-a+r,-b);s.lineTo(a-r,-b);s.quadraticCurveTo(a,-b,a,-b+r);s.lineTo(a,b-r);s.quadraticCurveTo(a,b,a-r,b);s.lineTo(-a+r,b);s.quadraticCurveTo(-a,b,-a,b-r);s.lineTo(-a,-b+r);s.quadraticCurveTo(-a,-b,-a+r,-b);return s;}
 function makePlate(y,name,isUpper){const s=outline();for(const p of [...small,...large,...pillars]){const h=new T.Path();const r=(isUpper||pillars.includes(p))?p.r:(p.r===.0085?.004:.007);h.absarc(p.x,-p.z,r,0,Math.PI*2,true);h.closePath();s.holes.push(h);}const geo=new T.ExtrudeGeometry(s,{depth:t,bevelEnabled:true,bevelSize:.00028,bevelThickness:.00020,bevelSegments:3,curveSegments:40,steps:1});const mesh=add(new T.Mesh(geo,mat),name);mesh.rotation.x=-Math.PI/2;mesh.position.y=y;return mesh;}
 makePlate(.0045,'Lower support plate',false);makePlate(.052,'Upper perforated tray',true);
 // Injection-molded lower support cups: tapered recessed seats with rounded rim.
 for(const [wells,inner,outer] of [[small,.004,.0065],[large,.007,.011]]){
  const profile=[[inner,0],[outer,0],[outer,.0006],[outer-.0006,.0012],[inner+.0012,.0022],[inner+.0003,.0016],[inner,0]].map(([x,y])=>new T.Vector2(x,y));
  const seats=new T.InstancedMesh(new T.LatheGeometry(profile,40),mat,wells.length),mx=new T.Matrix4();seats.name='Molded tapered lower tube seats';seats.castShadow=true;seats.receiveShadow=true;
  wells.forEach((p,i)=>{mx.makeTranslation(p.x,.0075,p.z);seats.setMatrixAt(i,mx);});seats.instanceMatrix.needsUpdate=true;g.add(seats);
 }

 function cyl(x,z,lo,hi,r1,r2,name){const m=add(new T.Mesh(new T.CylinderGeometry(r1,r2,hi-lo,24),mat),name);m.position.set(x,(lo+hi)/2,z);}
 for(const p of pillars){cyl(p.x,p.z,0,.0045,.0062,.0062,'Moulded foot');cyl(p.x,p.z,.0045,.052,.0045,.0045,'Detachable support upright');cyl(p.x,p.z,.052,H,.0032,.0032,'Snap fit pin');}
 g.userData.dimensions={width:L,height:H,depth:W,units:'m'};
 g.userData.wells={small:small.map(p=>({...p,y:.055,diameter:.017})),large:large.map(p=>({...p,y:.055,diameter:.030}))};
 g.userData.geometrySource='MUHWA dimensions, GenFollower RT00011 drawing as matched geometry; lower tip bores approximate';
 return g;
}
export function createPaxgeneTube(T,{filled=true}={}) {
  const group=new T.Group();
  group.name='BD PAXgene Blood RNA Tube 762165';
  const material=(options)=>new T.MeshPhysicalMaterial({
    clearcoat:.22,clearcoatRoughness:.16,specularIntensity:.78,ior:1.47,...options
  });
  const lathe=(name,profile,mat,order=0)=>{
    const mesh=new T.Mesh(new T.LatheGeometry(profile.map(([r,y])=>new T.Vector2(r,y)),48),mat);
    mesh.name=name;mesh.renderOrder=order;group.add(mesh);return mesh;
  };
  const cyl=(name,rTop,rBot,height,y,mat,open=false)=>{
    const mesh=new T.Mesh(new T.CylinderGeometry(rTop,rBot,height,48,1,open),mat);
    mesh.name=name;mesh.position.y=y;group.add(mesh);return mesh;
  };
  // Exact nominal geometry: 16 x 100 mm.
  // Clear thin-walled tube: low diffuse opacity avoids whitening the dark fill.
  const shell=material({color:filled?0x292a2d:0xf6f8fa,roughness:.065,transparent:true,opacity:filled?.17:.085,depthWrite:false,side:T.FrontSide,clearcoat:.85,clearcoatRoughness:.035,specularIntensity:1});
  lathe('Clear rounded PET wall',[[0,0],[.0028,.00035],[.0049,.0016],[.0065,.0035],[.0074,.0057],[.00765,.008],[.00765,.083],[.00745,.086],[.00712,.086],[.00725,.083],[.00725,.008],[.007,.006],[.006,.0042],[.0045,.0025],[.0026,.0012],[0,.0009]],shell,3);
  // 2.5 mL blood + 6.9 mL preservative, illustrative combined level.
  // Actual closed tube photographs show near-black burgundy by transmitted light.
  const level=filled?.0635:.044;
  const fluid=material(filled?{color:0x210408,roughness:.115,clearcoat:.72,clearcoatRoughness:.045,specularIntensity:.90}:{color:0xe7e1c8,roughness:.10,transparent:true,opacity:.48,depthWrite:false});
  lathe(filled?'Illustrative stabilized whole blood':'Clear RNA preservative',[[0,.0012],[.0025,.0016],[.0044,.0028],[.0059,.0044],[.0069,.0062],[.0071,.008],[.0071,level],[.0065,level-.00045],[0,level-.00065]],fluid,filled?0:1);
  let texture=null;
  if (typeof document!=='undefined') {
    const canvas=document.createElement('canvas');canvas.width=1536;canvas.height=1536;
    const ctx=canvas.getContext('2d');
    if(ctx) {
      const teal='#348493',red='#bc383b',paper='#faf9f4';
      const tx=(value,x,y,size,colour=teal,weight='normal',align='left')=>{
        ctx.fillStyle=colour;ctx.font=weight+' '+size+'px Arial,sans-serif';ctx.textAlign=align;ctx.fillText(value,x,y);
      };
      ctx.fillStyle=paper;ctx.fillRect(0,0,1536,1536);
      tx('PAXgene™',768,160,107,teal,'bold','center');
      ctx.fillStyle=red;ctx.fillRect(0,210,1536,155);
      tx('Blood RNA Tube',768,316,74,'#fff','bold','center');
      // Reference print runs along the tube axis, not across it.
      ctx.save();ctx.translate(475,1422);ctx.rotate(-Math.PI/2);
      tx('▥ PreAnalytiX GmbH',12,72,65,teal,'bold');
      tx('Feldbachstrasse',12,151,62);
      tx('8634 Hombrechtikon, CH',12,224,49);
      ctx.strokeStyle=teal;ctx.lineWidth=5;
      ctx.strokeRect(635,18,330,83);tx('STERILE R',800,79,55,teal,'bold','center');
      ctx.strokeRect(635,123,130,81);tx('IVD',700,181,53,teal,'bold','center');
      tx('CE',831,204,110,teal,'bold');
      tx('REF 762165',12,320,53,teal,'bold');
      tx('LOT',410,320,52,teal,'bold');
      ctx.beginPath();ctx.moveTo(510,329);ctx.lineTo(657,329);ctx.stroke();
      tx('EXP',685,320,55,teal,'bold');
      ctx.beginPath();ctx.moveTo(814,329);ctx.lineTo(980,329);ctx.stroke();
      // Deliberately non-scannable placeholder; actual lot and date are unknown.
      ctx.fillStyle='#edf0eb';ctx.fillRect(240,390,720,285);
      ctx.strokeStyle='#b2beb7';ctx.strokeRect(240,390,720,285);
      ctx.fillStyle='#38413d';
      for(let i=0;i<10;i++)for(let j=0;j<26;j++)if((i*19+j*31+i*j*13)%17<7)ctx.fillRect(260+j*26,410+i*24,17,15);
      ctx.fillStyle=paper;ctx.fillRect(320,488,560,75);
      tx('DEMO • NOT SCANNABLE',600,538,36,'#545f59','bold','center');
      ctx.restore();
      tx('2.5 mL',768,1501,82,red,'bold','center');
      texture=new T.CanvasTexture(canvas);texture.colorSpace=T.SRGBColorSpace;texture.anisotropy=8;
    }
  }
  const sticker=material({color:texture?0xffffff:0xf7f6ef,map:texture,roughness:.91,clearcoat:0,specularIntensity:.18,side:T.DoubleSide});
  const label=new T.Mesh(new T.CylinderGeometry(.00774,.00774,.045,64,1,true,-Math.PI*.78,Math.PI*1.56),sticker);
  label.name='Manufacturer-style product label';label.position.y=.0555;label.renderOrder=4;group.add(label);
  // Transparent Hemogard shield with short, warm red inner stopper.
  // Derived from the photographed filled and empty tube; not a manufacturer drawing.
  lathe('Red-orange rubber plug inside clear safety closure',[[0,.0896],[.0033,.0896],[.0046,.0912],[.00545,.092],[.00545,.0935],[.0068,.0942],[.0068,.0972],[.0062,.0984],[.004,.0984],[.0036,.0979],[0,.0979]],material({color:0x9b351f,roughness:.57,metalness:0}));
  lathe('Clear Hemogard moulded outer skirt',[[.00735,.0805],[.00772,.081],[.00775,.0819],[.00775,.0941],[.00764,.0948],[.00775,.0954],[.00775,.0983],[.0075,.0994],[.00712,.1],[.005,.1],[.005,.0989],[.00645,.0989],[.00707,.0981],[.00713,.0819],[.00735,.0805]],material({color:0xf1eee5,roughness:.14,transparent:true,opacity:.20,depthWrite:false,side:T.DoubleSide}),5);
  const collar=material({color:0xeee9df,roughness:.20,transparent:true,opacity:.31,depthWrite:false,side:T.DoubleSide});
  lathe('Lower translucent reinforcing collar',[[.00736,.0802],[.00785,.0802],[.00786,.0814],[.00765,.082],[.0072,.082],[.00736,.0802]],collar,6);
  lathe('Clear lower circumferential seam',[[.0075,.083],[.00769,.083],[.00782,.08318],[.00769,.08336],[.0075,.08336]],collar,6);
  lathe('Upper transparent retaining lip',[[.0071,.0988],[.0079,.0988],[.0079,.0993],[.00715,.1],[.005,.1],[.005,.099],[.0071,.0988]],collar,6);
  lathe('Red-orange annular closure face',[[.0035,.0982],[.0066,.0982],[.0068,.0978],[.0068,.0968],[.0035,.0968],[.0035,.0982]],material({color:0xd74e25,roughness:.5}),4);
  cyl('Recessed central rubber septum',.00342,.00342,.0007,.0973,material({color:0x963521,roughness:.75}));
  const ribMat=material({color:0xffffff,roughness:.16,transparent:true,opacity:.26,depthWrite:false});
  const ribs=new T.InstancedMesh(new RoundedBoxGeometry(.00024,.0121,.00020,2,.000035),ribMat,48),m=new T.Matrix4();
  for(let i=0;i<48;i++){const a=i*Math.PI*2/48;m.makeRotationY(a);m.setPosition(.00779*Math.sin(a),.0886,.00779*Math.cos(a));ribs.setMatrixAt(i,m);}
  ribs.instanceMatrix.needsUpdate=true;ribs.name='48 fine axial grip ribs, clear outer shell';ribs.renderOrder=6;group.add(ribs);
  group.userData={sku:'762165',dimensionsMeters:[.016,.1,.016],labelStatus:'Reference-based reconstruction; no sample, lot or expiry values',colorEvidence:['Boland Lab filled PAXgene image','PreAnalytiX collection poster','Fisher product photo'],visualBloodMaterial:'#210408',paxVisualRevision:'axial-label-dark-glossy-blood-v5'};
  return group;
}


export function createCryovial(T,{capColor=0xf0c32c,filled=true,plasmaAppearance="clear"}={}) {
 const g=new T.Group();g.name='CryoKING 2mL external thread';
 const m=p=>new T.MeshPhysicalMaterial({clearcoat:.13,clearcoatRoughness:.26,specularIntensity:.72,ior:1.49,...p});
 const body=m({color:0xf5f9f8,roughness:.065,transparent:true,opacity:.05,depthWrite:false,side:T.FrontSide,clearcoat:.55,clearcoatRoughness:.04,specularIntensity:.92,envMapIntensity:1.02});
 // Transparent molded PP shows stronger edges, rather than a milky uniform shell.
 function optical(mat,role,code){mat.userData.vialOptical=true;mat.customProgramCacheKey=()=> 'vial-optical-v27-'+role;mat.onBeforeCompile=shader=>{shader.fragmentShader=shader.fragmentShader.replace('#include <opaque_fragment>','float vialN=clamp(abs(dot(normalize(normal),normalize(vViewPosition))),0.0,1.0);float vialF=pow(1.0-vialN,3.0);'+code+'\n#include <opaque_fragment>');};return mat;}
 optical(body,'shell','diffuseColor.a=clamp(0.043+0.30*vialF,0.043,0.34);outgoingLight*=1.0+0.08*vialF;');
 const rim=optical(m({color:0xdce8e9,roughness:.13,transparent:true,opacity:.28,depthWrite:false,side:T.FrontSide,clearcoat:.52,clearcoatRoughness:.065,specularIntensity:.88}),'standing feet','diffuseColor.a=clamp(0.27+0.27*vialF,0.27,0.54);');
 const cap=m({color:capColor,roughness:.35,clearcoat:.32,clearcoatRoughness:.11,specularIntensity:.84});
 const white=m({color:0xf4f3ec,roughness:.74});
 const ink=m({color:0x222527,roughness:.66});
 const mesh=(name,geom,mat,x=0,y=0,z=0)=>{const o=new T.Mesh(geom,mat);o.name=name;o.position.set(x,y,z);g.add(o);return o;};
 const lathe=(name,points,mat,segments=96)=>mesh(name,new T.LatheGeometry(points.map(([r,y])=>new T.Vector2(r,y)),segments),mat);
 lathe('Translucent polypropylene shell',[[0,.0016],[.0028,.0019],[.0038,.0030],[.00465,.0047],[.00525,.0058],[.005375,.0066],[.005375,.0307],[.00495,.0322],[.00495,.0397],[.00425,.0397],[.00425,.033],[.004875,.0303],[.004875,.0065],[.003,.0033],[0,.0033],[0,.0016]],body);
 // The rounded tip is the lower end of the same molded shell, not an overlapping transparent mesh.
 for(let i=0;i<6;i++){const a=i*Math.PI/3;const sh=new T.Shape();sh.moveTo(.0014,.0013);sh.quadraticCurveTo(.0022,.0002,.0034,0);sh.lineTo(.00485,0);sh.quadraticCurveTo(.00525,0,.00546,.00048);sh.quadraticCurveTo(.00565,.00095,.00566,.0018);sh.lineTo(.00537,.0085);sh.quadraticCurveTo(.00530,.0089,.00515,.0088);sh.lineTo(.00330,.0040);sh.quadraticCurveTo(.0018,.0022,.0014,.0013);sh.closePath();const fin=mesh('Star standing fin '+i,new T.ExtrudeGeometry(sh,{depth:.00085,bevelEnabled:true,bevelSize:.00012,bevelThickness:.00012,bevelSegments:3,curveSegments:12}).translate(0,0,-.000425),rim);fin.rotation.y=a;fin.position.y=.00012;}
 if(filled){lathe('Illustrative refractive amber plasma',[[0,.0033],[.0029,.0036],[.0039,.0050],[.00475,.0067],[.00475,.0086],[.00475,.0098],[.00475,.0111],[.00475,.013],[.00475,.0155],[.00475,.0178],[.00475,.0193],[.00475,.0207],[.0045,.0204],[.0035,.02015],[.002,.0200],[0,.01995]],m((plasmaAppearance==="catalogueAmber"?{color:0xffffff,vertexColors:true,roughness:.13,transmission:.075,thickness:.009,attenuationColor:0xf1a209,attenuationDistance:.006,ior:1.334,specularIntensity:.38,clearcoat:.04,clearcoatRoughness:.065,side:T.DoubleSide}:{color:0xba8417,roughness:.045,transmission:0,transparent:true,opacity:.43,depthWrite:false,ior:1.334,specularIntensity:.7,clearcoat:.48,clearcoatRoughness:.045,side:T.FrontSide})),96);}
 lathe('Ribbed external screw cap',[[0,.0320],[.0061,.0320],[.00655,.0325],[.00655,.0393],[.0061,.0398],[.0061,.0402],[.00635,.0405],[.00635,.04595],[.00615,.04625],[.0059,.0465],[0,.0465],[0,.0320]],cap);
 const matrix=new T.Matrix4();for(const [radius,height,y] of [[.00654,.0062,.0359],[.00635,.0050,.0432]]){const ribs=new T.InstancedMesh(new RoundedBoxGeometry(.00040,height,.00030,2,.000055),cap,32);for(let i=0;i<32;i++){const a=i*Math.PI*2/32;matrix.makeRotationY(a);matrix.setPosition(radius*Math.sin(a),y,radius*Math.cos(a));ribs.setMatrixAt(i,matrix);}ribs.instanceMatrix.needsUpdate=true;g.add(ribs);}
 // Label reproduces the visible CryoKING wordmark and clear white marking area.
 const texture=canvasTexture(T,1024,1536,(c,w0,h0)=>{c.scale(2,2);const w=512,h=768;c.clearRect(0,0,w,h);c.fillStyle='#f6f5ef';c.fillRect(20,35,w-40,h-70);c.fillStyle='#414141';c.textAlign='center';c.font='italic bold 44px Arial';c.fillText('Cryo',w/2,102);c.font='italic bold 65px Arial';c.fillText('KING',w/2,161);});
 const paper=texture?m({map:texture,transparent:true,depthWrite:false,roughness:.92,clearcoat:0,specularIntensity:.20,side:T.DoubleSide}):white;
 mesh('White writing area and product marking',new T.CylinderGeometry(.005414,.005414,.024,96,1,true,-1.12,2.24),paper,0,.0215).renderOrder=3;
 const scale=canvasTexture(T,704,1536,(c,w0,h0)=>{c.scale(2,2);const w=352,h=768;c.clearRect(0,0,w,h);c.strokeStyle='#252525';c.fillStyle='#252525';c.lineWidth=7;c.textAlign='left';c.font='bold 39px Arial';for(const [txt,y] of [['1.8',72],['1.5',202],['1.0',425],['0.5',640]]){c.beginPath();c.moveTo(25,y);c.lineTo(140,y);c.stroke();c.fillText(txt,165,y+12);if(txt==='1.5'){c.font='bold 31px Arial';c.fillText('ml',180,y+55);c.font='bold 39px Arial';}}});
 if(scale){const a=mesh('Printed volume graduation',new T.CylinderGeometry(.00545,.00545,.024,96,1,true,1.25,1.75),new T.MeshBasicMaterial({map:scale,transparent:true,depthWrite:false,side:T.DoubleSide,toneMapped:false}),0,.021);a.renderOrder=4;}
 else for(let i=0;i<8;i++)mesh('Graduation '+i,new T.CylinderGeometry(.00545,.00545,.00018,4,1,true,1.2,(i%2===0?.00155:.00082)/.00545),ink,0,.0116+i*.00245);

  const plasmaOptics = g.getObjectByName('Illustrative refractive amber plasma');
  if(plasmaOptics&&plasmaAppearance!=='catalogueAmber')optical(plasmaOptics.material,'clear plasma path','diffuseColor.a=clamp(0.20+0.22*vialN,0.20,0.42);outgoingLight*=1.0+0.06*vialF;');
  if (plasmaOptics && plasmaAppearance==="catalogueAmber") {
    const pos=plasmaOptics.geometry.getAttribute('position'), optical=new Float32Array(pos.count*3);
    const pale=new T.Color('#ffdc94'), amber=new T.Color('#f7a000'), meniscus=new T.Color('#c4994a'), c=new T.Color();
    for(let j=0;j<pos.count;j++) {
      const y=pos.getY(j), depth=Math.min(1,Math.max(0,(y-.0098)/.0013));
      c.copy(pale).lerp(amber,depth*depth*(3-2*depth));
      const surface=Math.min(1,Math.max(0,(y-.0193)/.0014));
      c.lerp(meniscus,surface*.55);
      optical[3*j]=c.r;optical[3*j+1]=c.g;optical[3*j+2]=c.b;
    }
    plasmaOptics.geometry.setAttribute('color',new T.BufferAttribute(optical,3));
  }
  g.rotation.y=-Math.PI*.48;
 g.userData={sku:'88-3200 white / 88-3204 yellow',heightM:.0465,maxDiameterM:.0135,bodyDiameterM:.01075,reference:'Biologix BD-T0072 / traditional vial catalog',barcoded:false,illustrativeSpecimen:filled,visualPlasmaMaterial:plasmaAppearance==='catalogueAmber'?'#f7a000':'#ba8417',plasmaAppearance,colorEvidence:'NCRAD ACT manual p17 + PSU Biobank K2 EDTA photographs; clear pale gold optical illustration, not a calibrated color standard; plasma-edta-clear-gold-v11'};g.traverse(o=>{if(o.isMesh&&o.name==="Illustrative refractive amber plasma"&&o.material.transmission===0)o.renderOrder=2;else if(o.isMesh&&o.name==="Translucent polypropylene shell")o.renderOrder=4;else if(o.isMesh&&(o.name==='Printed volume graduation'||o.name==='White writing area and product marking')){const m=o.material;m.transparent=false;m.alphaTest=.16;m.alphaToCoverage=true;m.depthWrite=true;m.side=T.DoubleSide;m.needsUpdate=true;}});return g;
}

export function createCryobox(T,{lidOpen=false}={}) {
 const g=new T.Group();g.name='Nalgene 867013-0243 CryoBox';
 // External envelope and 81-place array verified by manufacturer; fine tooling dimensions are estimates.
 const W=.133,H=.052,bodyW=.129,bodyTop=.0255,inside=.124,pitch=inside/9;
 const t=.002,bottom=.0028,lt=.0015,skirtLow=.0240,capT=.00155;
 const white=new T.MeshPhysicalMaterial({color:0xc7c8c8,roughness:.31,metalness:0,clearcoat:.19,clearcoatRoughness:.18,ior:1.58,envMapIntensity:.7});
 const blue=new T.MeshPhysicalMaterial({color:0x033674,roughness:.17,metalness:0,clearcoat:.64,clearcoatRoughness:.06,ior:1.58,envMapIntensity:.65});
 const ink=new T.MeshBasicMaterial({color:0x164d88});
 const clearTop=new T.MeshPhysicalMaterial({color:0xffffff,roughness:.055,metalness:0,transmission:.98,opacity:1,transparent:false,thickness:capT,ior:1.58,attenuationColor:0xf5fbff,attenuationDistance:.18,clearcoat:.12,clearcoatRoughness:.055,depthWrite:false,side:T.FrontSide,envMapIntensity:1,specularIntensity:1});clearTop.userData.cryoboxOptical=true;
 const clearRim=clearTop.clone();clearRim.thickness=lt;clearRim.roughness=.065;clearRim.userData.cryoboxOptical=true;
 const base=new T.Group();base.name='white body and blue 9x9 insert';g.add(base);
 const lid=new T.Group();lid.name='clear keyed removable lid';g.add(lid);
 function roundedPath(w,d,r,Path=T.Shape,clip=0,notch=false){const s=new Path(),a=w/2,b=d/2;r=Math.min(r,a,b);const c=clip?Math.min(clip,a,b):r;s.moveTo(-a+c,-b);if(notch){s.lineTo(-.012,-b);s.lineTo(-.010,-b+.0011);s.lineTo(.010,-b+.0011);s.lineTo(.012,-b);}s.lineTo(a-r,-b);s.quadraticCurveTo(a,-b,a,-b+r);s.lineTo(a,b-r);s.quadraticCurveTo(a,b,a-r,b);if(notch){s.lineTo(.012,b);s.lineTo(.010,b-.0011);s.lineTo(-.010,b-.0011);s.lineTo(-.012,b);}s.lineTo(-a+r,b);s.quadraticCurveTo(-a,b,-a,b-r);s.lineTo(-a,-b+c);if(clip)s.lineTo(-a+c,-b);else s.quadraticCurveTo(-a,-b,-a+r,-b);s.closePath();return s;}
 function formed(parent,name,w,d,lo,hi,r,mat,wall=0,b=.0003,order=0,keyClip=0,notch=false){
  const s=roundedPath(w-2*b,d-2*b,Math.max(.0002,r-b),T.Shape,keyClip,notch);
  if(wall){s.holes.push(roundedPath(w-2*wall+2*b,d-2*wall+2*b,Math.max(.0002,r-wall+b),T.Path,keyClip));}
  const mesh=new T.Mesh(new T.ExtrudeGeometry(s,{depth:hi-lo-2*b,bevelEnabled:b>0,bevelThickness:b,bevelSize:b,bevelSegments:3,curveSegments:12,steps:1}),mat);
  mesh.rotation.x=-Math.PI/2;mesh.position.y=lo+b;mesh.name=name;mesh.renderOrder=order;parent.add(mesh);return mesh;
 }
 function batch(parent,name,material,specs){
  const positions=[],normals=[];
  for(const [w,h,d,x,y,z] of specs){const radius=Math.min(.00036,w*.22,h*.22,d*.22);const indexed=new RoundedBoxGeometry(w,h,d,2,radius),geo=indexed.index?indexed.toNonIndexed():indexed,p=geo.getAttribute('position'),n=geo.getAttribute('normal');
   for(let i=0;i<p.count;i++){positions.push(p.getX(i)+x,p.getY(i)+y,p.getZ(i)+z);normals.push(n.getX(i),n.getY(i),n.getZ(i));}geo.dispose();if(indexed!==geo)indexed.dispose();}
  const geo=new T.BufferGeometry();geo.setAttribute('position',new T.Float32BufferAttribute(positions,3));geo.setAttribute('normal',new T.Float32BufferAttribute(normals,3));geo.computeBoundingBox();geo.computeBoundingSphere();const mesh=new T.Mesh(geo,material);mesh.name=name;parent.add(mesh);return mesh;
 }
 const floorB=.00018,floorW=bodyW-.0006;
 const floor=roundedPath(floorW-2*floorB,floorW-2*floorB,.0022);
 const boreCenters=[];for(const x of [-.0385,.0385])for(const z of [-.0385,.0385]){const path=new T.Path();path.absarc(x,-z,.0013,0,Math.PI*2,true);path.closePath();floor.holes.push(path);boreCenters.push({x,z});}
 const undersideSlots=[{x:-.0605,z:0,w:.0016,d:.029},{x:.0605,z:0,w:.0016,d:.029},{x:0,z:.0605,w:.032,d:.0016}];
 for(const {x,z,w,d} of undersideSlots){const path=new T.Path(),a=w/2,b=d/2,v=-z;const r=Math.min(.00025,a*.6,b*.6);path.moveTo(x-a+r,v-b);path.lineTo(x+a-r,v-b);path.quadraticCurveTo(x+a,v-b,x+a,v-b+r);path.lineTo(x+a,v+b-r);path.quadraticCurveTo(x+a,v+b,x+a-r,v+b);path.lineTo(x-a+r,v+b);path.quadraticCurveTo(x-a,v+b,x-a,v+b-r);path.lineTo(x-a,v-b+r);path.quadraticCurveTo(x-a,v-b,x-a+r,v-b);path.closePath();floor.holes.push(path);}
 const fm=new T.Mesh(new T.ExtrudeGeometry(floor,{depth:bottom-2*floorB,bevelEnabled:true,bevelThickness:floorB,bevelSize:floorB,bevelSegments:2,curveSegments:16,steps:1}),white);fm.name='white molded base plate with four bores and three observed edge slots';fm.rotation.x=-Math.PI/2;fm.position.y=floorB;base.add(fm);
 formed(base,'white continuous rounded tray wall',bodyW-.0006,bodyW-.0006,bottom-.0003,.0234,.0026,white,t);formed(base,'white keyed upper seating lip with molded edge relief',bodyW,bodyW,.0232,bodyTop,.0026,white,t,.00020,0,.0058,true);
 // Exact Fisher photo shows a raised perforated blue deck and open band above a much shorter white base.
 const dividerBase=.0032,deckLo=.0323,deckHi=.0348,rail=.00165,railH=deckHi-deckLo;
 // One injection-molded plate with rounded, true through-holes rather than overlapping rails.
 const plate=roundedPath(bodyW-.0006,bodyW-.0006,.0025,T.Shape,.0058),holeW=pitch-rail,hr=.0012;
 for(let r=0;r<9;r++)for(let c=0;c<9;c++){
  const x=(c-4)*pitch,z=-(r-4)*pitch,a=holeW/2,q=hr,hole=new T.Path();
  hole.moveTo(x-a+q,z-a);hole.lineTo(x+a-q,z-a);hole.quadraticCurveTo(x+a,z-a,x+a,z-a+q);hole.lineTo(x+a,z+a-q);hole.quadraticCurveTo(x+a,z+a,x+a-q,z+a);hole.lineTo(x-a+q,z+a);hole.quadraticCurveTo(x-a,z+a,x-a,z+a-q);hole.lineTo(x-a,z-a+q);hole.quadraticCurveTo(x-a,z-a,x-a+q,z-a);hole.closePath();plate.holes.push(hole);
 }
 const deck=new T.Mesh(new T.ExtrudeGeometry(plate,{depth:deckHi-deckLo-.00036,bevelEnabled:true,bevelThickness:.00018,bevelSize:.00018,bevelSegments:3,curveSegments:8,steps:1}),blue);deck.name='blue 81 open square pocket insert';
 const numBump=canvasTexture(T,2048,2048,(ctx,w,h)=>{ctx.fillStyle='#808080';ctx.fillRect(0,0,w,h);ctx.fillStyle='#bbb';ctx.font='bold 18px Arial';ctx.textBaseline='middle';ctx.textAlign='center';const pad=(bodyW-inside)/bodyW*w/2,step=inside/bodyW*w/9;for(let r=0;r<9;r++)for(let c=0;c<9;c++)ctx.fillText(String(r*9+c+1),pad+(c+.5)*step,pad+(r+1)*step);});
 if(numBump){numBump.colorSpace=T.NoColorSpace;const topMat=blue.clone();topMat.roughness=.22;topMat.specularIntensity=.48;topMat.clearcoat=.27;topMat.clearcoatRoughness=.095;topMat.bumpMap=numBump;topMat.bumpScale=.00012;const uv=deck.geometry.attributes.uv,pos=deck.geometry.attributes.position;for(let i=0;i<uv.count;i++)uv.setXY(i,pos.getX(i)/bodyW+.5,pos.getY(i)/bodyW+.5);uv.needsUpdate=true;deck.material=[topMat,blue];}
 deck.rotation.x=-Math.PI/2;deck.position.y=deckLo+.00018;base.add(deck);
 formed(base,'visible blue molded outer skirt',bodyW,bodyW,bodyTop-.0002,deckLo+.00022,.0028,blue,.0019,.0003,0,.0058);
 const webLo=.0038,webHi=deckLo+.00015,webT=.00105,materialBoundary=.0283;
 function moldedLattice(name,mat,lo,hi,wt){
  const wrap=roundedPath(inside+wt-.00014,inside+wt-.00014,.00065,T.Shape),holeW=pitch-wt,rr=.00046;
  for(let r=0;r<9;r++)for(let c=0;c<9;c++){
   const x=(c-4)*pitch,z=-(r-4)*pitch,a=holeW/2,h=new T.Path();
   h.moveTo(x-a+rr,z-a);h.lineTo(x+a-rr,z-a);h.quadraticCurveTo(x+a,z-a,x+a,z-a+rr);h.lineTo(x+a,z+a-rr);h.quadraticCurveTo(x+a,z+a,x+a-rr,z+a);h.lineTo(x-a+rr,z+a);h.quadraticCurveTo(x-a,z+a,x-a,z+a-rr);h.lineTo(x-a,z-a+rr);h.quadraticCurveTo(x-a,z-a,x-a+rr,z-a);h.closePath();wrap.holes.push(h);
  }
  const bevel=.00007,geo=new T.ExtrudeGeometry(wrap,{depth:hi-lo-2*bevel,bevelEnabled:true,bevelThickness:bevel,bevelSize:bevel,bevelSegments:2,curveSegments:4,steps:1});
  const m=new T.Mesh(geo,mat);m.name=name;m.rotation.x=-Math.PI/2;m.position.y=lo+bevel;base.add(m);
 }
 moldedLattice('deep 81 individual compartment walls',white,webLo,materialBoundary+.00008,webT);
 moldedLattice('colored upper well grid walls',blue,materialBoundary-.00008,webHi,.00094);
 // Curved lower vial-centering guides observed in matched white family; dimensions inferred, not certified.
 const seatCorners=[[.0059,.0032],[.00644,.0032],[.00645,.0042],[.00634,.0082],[.00616,.0087],[.00602,.0083],[.00590,.0048]].map(([r,y])=>new T.Vector2(r,y));
 // Rounded injection-molded profile; convex interpolation never reduces the original minimum clearance.
 let rounded=seatCorners;for(let n=0;n<1;n++){const next=[];for(let i=0;i<rounded.length;i++){const a=rounded[i],b=rounded[(i+1)%rounded.length];next.push(a.clone().lerp(b,.18),a.clone().lerp(b,.82));}rounded=next;}
 const seatProfile=[...rounded,rounded[0].clone()];
 const seatPos=[],seatNorm=[],capTriangles=T.ShapeUtils.triangulateShape(rounded,[]);
 for(let k=0;k<4;k++){
  const sweep=Math.PI/2-.48,start=k*Math.PI/2-sweep/2;
  const pg=new T.LatheGeometry(seatProfile,24,start,sweep),g2=pg.index?pg.toNonIndexed():pg;
  const pp=g2.attributes.position,nn=g2.attributes.normal;for(let i=0;i<pp.count;i++){seatPos.push(pp.getX(i),pp.getY(i),pp.getZ(i));seatNorm.push(nn.getX(i),nn.getY(i),nn.getZ(i));}
  for(const [phi,sign] of [[start,-1],[start+sweep,1]]){
   const normal=new T.Vector3(sign*Math.cos(phi),0,-sign*Math.sin(phi));
   const point=i=>new T.Vector3(rounded[i].x*Math.sin(phi),rounded[i].y,rounded[i].x*Math.cos(phi));
   for(const tri of capTriangles){const v=tri.map(point),cross=v[1].clone().sub(v[0]).cross(v[2].clone().sub(v[0]));if(cross.dot(normal)<0)[v[1],v[2]]=[v[2],v[1]];
    for(const p of v){seatPos.push(p.x,p.y,p.z);seatNorm.push(normal.x,normal.y,normal.z);}
   }
  }
  g2.dispose();if(g2!==pg)pg.dispose();
 }
 const sg=new T.BufferGeometry();sg.setAttribute('position',new T.Float32BufferAttribute(seatPos,3));sg.setAttribute('normal',new T.Float32BufferAttribute(seatNorm,3));sg.computeBoundingBox();sg.computeBoundingSphere();
 const seats=new T.InstancedMesh(sg,white,81);seats.name='81 curved lower vial-centering seats';const sm=new T.Matrix4();let si=0;
 for(let r=0;r<9;r++)for(let c=0;c<9;c++){sm.makeTranslation((c-4)*pitch,0,(r-4)*pitch);seats.setMatrixAt(si++,sm);}seats.instanceMatrix.needsUpdate=true;base.add(seats);
 formed(lid,'optically clear lid cap',W,W,H-capT,H,.0034,clearTop,0,.00029,3,.0058);
 formed(lid,'clear continuous molded skirt',W,W,skirtLow,H-capT+.00012,.0034,clearRim,lt,.00026,2,.0058);
 // Small asymmetric molded registration cue; position and exact tool profile estimated.
 // Molded transparent reinforcing edges and front/side vertical ribs visible in the exact photo.
 const edgeMat=clearRim.clone();edgeMat.thickness=.0022;edgeMat.roughness=.045;edgeMat.userData.cryoboxOptical=true;
 const outerEdgeMat=edgeMat.clone();outerEdgeMat.userData.cryoboxOptical=true;formed(lid,'clear slender polished outer upper edge',W,W,H-.0010,H-.00008,.0034,outerEdgeMat,.00065,.00012,3,.0058);
 formed(lid,'clear slender polished inner upper edge',W-.0022,W-.0022,H-.0018,H-.0010,.0029,edgeMat,.00048,.00010,3,.0058);
 const toolingRingGeo=new T.TorusGeometry(.0014,.00011,7,24);for(const x of [-.0385,.0385])for(const z of [-.0385,.0385]){const ring=new T.Mesh(toolingRingGeo,edgeMat);ring.name='approximate clear circular molded tooling detail';ring.rotation.x=-Math.PI/2;ring.position.set(x,H-.00014,z);ring.renderOrder=3;lid.add(ring);}
 formed(lid,'clear narrow lower molded edge',W,W,skirtLow,skirtLow+.0010,.0034,outerEdgeMat,.00078,.00012,3,.0058);
 const ribH=H-capT-(deckHi-.001),ribP=new T.Shape();ribP.moveTo(-.0010,0);ribP.lineTo(.0010,0);ribP.lineTo(.00065,.0016);ribP.lineTo(.00045,.003);ribP.lineTo(.00045,ribH-.002);ribP.lineTo(.0008,ribH-.0005);ribP.lineTo(.0008,ribH);ribP.lineTo(-.0008,ribH);ribP.lineTo(-.0008,ribH-.0005);ribP.lineTo(-.00045,ribH-.002);ribP.lineTo(-.00045,.003);ribP.lineTo(-.00065,.0016);ribP.closePath();
 const rg=new T.ExtrudeGeometry(ribP,{depth:.0007,bevelEnabled:true,bevelThickness:.00012,bevelSize:.00012,bevelSegments:2,curveSegments:3,steps:1});rg.translate(0,0,-.00035);
 function putRib(x,z,rot){const m=new T.Mesh(rg,edgeMat);m.name='tapered molded clear-lid stiffener';m.position.set(x,deckHi-.001,z);m.rotation.y=rot;m.renderOrder=3;lid.add(m);}
 for(const x of [-.020,.022])for(const z of [-W/2+.00065,W/2-.00065])putRib(x,z,z<0?Math.PI:0);
 for(const z of [-.020,.022])for(const x of [-W/2+.00065,W/2-.00065])putRib(x,z,x<0?-Math.PI/2:Math.PI/2);
 const catchShape=roundedPath(.0122,.0034,.00045);catchShape.holes.push(roundedPath(.0105,.0019,.00025,T.Path));const cg=new T.ExtrudeGeometry(catchShape,{depth:.00065,bevelEnabled:true,bevelThickness:.00010,bevelSize:.00010,bevelSegments:2,curveSegments:6,steps:1});cg.translate(0,0,-.000325);
 for(const x of [-.040,.040])for(const z of [-W/2+.00065,W/2-.00065]){const m=new T.Mesh(cg,clearRim);m.name='molded stepped rectangular retention tab';m.position.set(x,deckHi-.0018,z);if(z<0)m.rotation.y=Math.PI;m.renderOrder=3;lid.add(m);}
 const key=formed(lid,'asymmetric keyed-lid cue',.006,.0012,skirtLow+.0007,skirtLow+.0032,.00045,clearRim,0,.00015,2);key.position.x=-.041;key.position.z=W/2-.0008;
 const tex=canvasTexture(T,3072,3072,(ctx,w,h)=>{
  ctx.clearRect(0,0,w,h);ctx.strokeStyle='#286b83';ctx.lineWidth=7;ctx.fillStyle='#286b83';
  const pad=(W-inside)/2/W*w,step=inside/W*w/9,printX0=.0183*w,printStepX=.1061*w;
  for(let i=1;i<9;i++){const y=pad+i*step,x=printX0+i*printStepX;ctx.beginPath();ctx.moveTo(x,pad);ctx.lineTo(x,h-pad);ctx.moveTo(printX0,y);ctx.lineTo(printX0+9*printStepX,y);ctx.stroke();}
  ctx.font='500 88px Arial';ctx.textAlign='right';ctx.textBaseline='bottom';
  for(let r=0;r<9;r++)for(let c=0;c<9;c++){
   const x=printX0+(c+.89)*printStepX,y=pad+(r+.91)*step;
   ctx.fillText(String(r*9+c+1),x,y);
  }
  ctx.fillStyle='#286b83';ctx.textAlign='left';ctx.textBaseline='middle';ctx.font='bold 98px Arial';ctx.fillText('NALGENE®',pad+75,pad*.42);
  ctx.textAlign='right';ctx.font='76px Arial';ctx.fillText('Made in England',w-pad-18,pad*.48);
 });
 if(tex){const mark=new T.Mesh(new T.PlaneGeometry(W,W),new T.MeshBasicMaterial({map:tex,transparent:true,alphaTest:.08,depthWrite:false,side:T.DoubleSide,toneMapped:false}));mark.name='Blue sequential 1–81 registered printed lid';mark.rotation.x=-Math.PI/2;mark.position.y=H+.00020;mark.renderOrder=6;lid.add(mark);}
 else {const marks=[],thin=.00015;for(let i=0;i<=9;i++){const a=-inside/2+i*pitch;marks.push([thin,.00006,inside,a,H+.00020,0],[inside,.00006,thin,0,H+.00020,a]);}batch(lid,'Blue printed grid fallback',ink,marks).renderOrder=6;}
 const slots=[];for(let r=0;r<9;r++)for(let c=0;c<9;c++)slots.push({slot:String.fromCharCode(65+r)+(c+1),number:r*9+c+1,x:(c-4)*pitch,y:dividerBase,z:(r-4)*pitch});
 g.userData={manufacturer:'Thermo Scientific Nalgene',sku:'867013-0243',fisherSku:'1417563',dimensionsMeters:[W,H,W],slots,slotPitchEstimate:pitch,gridSpanMeters:inside,gridOriginMeters:-inside/2,estimatedBodyWidthMeters:bodyW,lidInnerWidthMeters:W-2*lt,estimatedWhiteBaseHeightMeters:bodyTop,estimatedDeckHeightMeters:deckHi,estimatedSeatHeightMeters:dividerBase,estimatedOpenWidthMeters:pitch-rail-.00036,estimatedSeatInnerDiameterMeters:.0118,undersideBores:boreCenters,undersideSlots,geometryStatus:'verified envelope; tooling and deck estimated from exact blue and matched family low-angle photos; actual compatibility unverified'};
 const keyBody=roundedPath(bodyW,bodyW,.0026,T.Shape,.0058).getPoints(20),keyLid=roundedPath(W-2*lt,W-2*lt,.002,T.Shape,.0058).getPoints(20);
 function insidePoly(x,z,polygon){let inside=false;for(let i=0,j=polygon.length-1;i<polygon.length;j=i++){const a=polygon[i],b=polygon[j];if((a.y>z)!==(b.y>z)&&x<(b.x-a.x)*(z-a.y)/(b.y-a.y)+a.x)inside=!inside;}return inside;}
 g.canLidFitQuarterTurn=q=>{const a=q*Math.PI/2,co=Math.cos(a),si=Math.sin(a);return keyBody.every(v=>insidePoly(v.x*co-v.y*si,v.x*si+v.y*co,keyLid));};
 const opticalParts=[[clearTop,capT,.035,.07],[clearRim,lt,.045,.10],[edgeMat,.0022,.035,.18],[outerEdgeMat,.001,.048,.23]];
 for(const [i,[m]] of opticalParts.entries()){
  const strength=[.30,.48,.56,.57][i],lo=[.04,.082,.29,.38][i],hi=[.42,.65,.80,.86][i];
  m.customProgramCacheKey=()=> 'sculta-cryobox-fresnel-v23-'+i+'-'+(m.userData.fresnelMode?'on':'off');
  m.onBeforeCompile=shader=>{if(m.userData.fresnelMode){shader.fragmentShader=shader.fragmentShader.replace('#include <opaque_fragment>', 'float scultaF=0.0505+0.9495*pow(1.0-clamp(abs(dot(normalize(normal),normalize(vViewPosition))),0.0,1.0),5.0);diffuseColor.a=clamp(diffuseColor.a+scultaF*'+strength.toFixed(2)+','+lo.toFixed(3)+','+hi.toFixed(2)+');outgoingLight*=1.0+0.12*scultaF;\n#include <opaque_fragment>');}};
 }
 g.setLidOptics=physical=>{for(const [i,[m,th,r,a]] of opticalParts.entries()){
 m.transmission=0;m.transparent=true;m.opacity=physical?[.025,.085,.31,.42][i]:a;m.thickness=0;
 m.roughness=physical?[.045,.050,.035,.060][i]:r+.025;
 m.color.set(physical?[0xf8fcff,0xe2edf5,0xe3eef7,0x526c80][i]:0xe2e8ed);
 m.clearcoat=physical?[.20,.55,.90,.75][i]:.26;m.clearcoatRoughness=physical?[.055,.055,.040,.055][i]:.06;
 m.specularIntensity=1;m.envMapIntensity=physical?[1,1.12,1.28,1.06][i]:1;m.depthWrite=false;m.depthTest=true;m.userData.cryoboxOptical=true;m.userData.fresnelMode=physical;m.needsUpdate=true;
 }g.userData.lidOptics=physical?'fresnel-clarity':'low-alpha';};
 g.setLidPose=mode=>{if(!['closed','lifted','removed','underside'].includes(mode))throw new Error('lid pose');lid.rotation.set(0,0,0);lid.position.set(0,0,0);if(mode==='lifted')lid.position.y=deckHi-skirtLow+.003;if(mode==='removed')lid.position.set(.146,-skirtLow,0);if(mode==='underside'){lid.rotation.x=Math.PI;lid.position.set(.146,H,0);}g.userData.lidPose=mode;g.userData.lidOpen=mode!=='closed';g.updateMatrixWorld(true);};g.setLidOpen=open=>g.setLidPose(open?'removed':'closed');g.setLidOpen(lidOpen);g.setLidOptics(true);return g;
}
