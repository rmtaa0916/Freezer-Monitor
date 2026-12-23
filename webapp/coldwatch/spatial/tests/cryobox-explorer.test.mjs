import test from 'node:test';
import assert from 'node:assert/strict';
import * as T from 'three';
import {virtualBoxLayout,SLOT_IDS,createCryoboxExplorer} from '../src/model/cryobox-explorer.js';
test('illustrative box layout is bounded and positions are unique',()=>{
 const boxes=virtualBoxLayout(10,7);assert.equal(boxes.length,17);assert.equal(new Set(boxes.map(x=>x.x+','+x.z)).size,17);assert.equal(virtualBoxLayout(99,99).length,20);
 assert.equal(SLOT_IDS.length,81);assert.equal(SLOT_IDS[0],'A1');assert.equal(SLOT_IDS.at(-1),'I9');assert.equal(new Set(SLOT_IDS).size,81);
});
test('cryobox selection, lid and focus are virtual and restore correctly',()=>{
 const root=new T.Group(),hinge=new T.Group();root.add(hinge);
 const door=new T.Mesh(new T.BoxGeometry(.7,.3,.03));door.position.set(0,1.1,.35);hinge.add(door);
 const explorer=createCryoboxExplorer(root,hinge,{normal:10,activated:7});
 assert.equal(explorer.boxes.length,17);assert.equal(explorer.selectedIndex,-1);assert.equal(explorer.openBox(7).type,'normal');assert.equal(explorer.selectedIndex,7);
 assert.equal(explorer.lidOpen,false);assert.equal(explorer.setLid(true),true);
 explorer.setOccupancy(['A1','I9','BAD']);assert(explorer.focusPoint('box').z>.5);assert(explorer.focusPoint('shelf').z<.3);
 explorer.returnBox();assert.equal(explorer.selectedIndex,-1);assert.equal(explorer.lidOpen,false);assert.equal(explorer.openBox(30),null);
});
