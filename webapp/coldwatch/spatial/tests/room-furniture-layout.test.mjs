import test from 'node:test';
import assert from 'node:assert/strict';
import * as T from 'three';
import {FURNITURE_LAYOUT,validPlacement,validSupport,overlaps} from '../src/model/room-furniture-layout.mjs';
import {createOptics} from '../src/model/room-reference-optics.mjs';
import {FURNITURE_ENV} from '../src/model/room-metal-environment.mjs';
test('catalog furniture fits illustrative room, clear of protected equipment and door arc',()=>{
 const existing=[{name:'freezer',min:[-.548,.055,-.509],max:[.510,2.035,.49]},
 {name:'workstation',min:[-2.72,.06,-1.28],max:[-1.52,.905,-.672]},
 {name:'camera',min:[1.05,.055,.86],max:[1.55,1.75,1.40]},
 {name:'window',min:[-3.44,1.26,-.52],max:[-3.43,2.26,.98]},
 {name:'plaque',min:[-3.44,1.78,-1.45],max:[-1.46,2.62,-1.40]}];
 const entries=Object.entries(FURNITURE_LAYOUT);
 for(const [name,f] of entries){
  assert(validPlacement(f.bounds,{floorFurniture:!!f.ground}),name+' room clearance');
  if(f.support)assert(validSupport(f.bounds,f.support),name+' support clearance');
  for(const b of existing)if(f.support?.owner!==b.name)assert(!overlaps(f.bounds,b),name+' protected bounds');
  for(const [other,b] of entries)if(other!==name&&f.support?.owner!==other&&b.support?.owner!==name)assert(!overlaps(f.bounds,b.bounds),name+' furniture overlap');
 }
 assert(!validPlacement({min:[2.0,.055,-1],max:[2.3,.8,-.6]},{floorFurniture:true}));
 const tote=FURNITURE_LAYOUT['akromils-39085-blue'];assert(!validSupport({...tote.bounds,max:[tote.bounds.max[0],tote.support.ceilingY+.001,tote.bounds.max[2]]},tote.support));
});
test('furniture-only shared low-cost metal environment and alpha glass',()=>{
 let o=createOptics({roomMode:true});
 const chrome=new T.MeshStandardMaterial({metalness:.96,roughness:.16});chrome.name='polished_chrome';
 const brushed=new T.MeshStandardMaterial({metalness:.8,roughness:.32});brushed.name='brushed_pull';
 const glass=new T.MeshPhysicalMaterial({transmission:.95,roughness:.04});glass.name='tempered_glass_5mm';
 const ordinary=new T.MeshStandardMaterial({metalness:.8});ordinary.name='existing';
 const g=new T.Group();for(const m of [chrome,brushed,glass])g.add(new T.Mesh(new T.BoxGeometry(1,1,1),m));o.apply(g,{furniture:true});
 assert.equal(chrome.envMap,brushed.envMap);assert.equal(brushed.envMap,glass.envMap);
 assert.equal(chrome.envMap.image.width,FURNITURE_ENV.width);assert.equal(chrome.envMap.mapping,T.EquirectangularReflectionMapping);
 assert.equal(glass.transmission,0);assert(glass.transparent);assert.equal(glass.thickness,.005);
 const existing=new T.Group();existing.add(new T.Mesh(new T.BoxGeometry(1,1,1),ordinary));o.apply(existing);
 assert.equal(ordinary.envMap,null);assert.equal(chrome.roughness,.16);
 let disposed=0;chrome.envMap.addEventListener('dispose',()=>disposed++);o.dispose();assert.equal(disposed,1);
});
