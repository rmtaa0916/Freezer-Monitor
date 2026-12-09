import test from 'node:test';
import assert from 'node:assert/strict';
import * as THREE from 'three';
import {readFileSync} from 'node:fs';
const s=readFileSync(new URL('../src/app.js',import.meta.url),'utf8');
const start=s.indexOf('function makeSurface('),end=s.indexOf('function createScene()',start);
const ctx={createRadialGradient:()=>({addColorStop(){}}),fillRect(){}};
const document={createElement:()=>({width:0,height:0,getContext:()=>ctx})};
const room=new Function('THREE','document','let scene=new THREE.Scene();'+s.slice(start,end)+';return createLabEnvironment();')(THREE,document);
test('grounded laboratory room is static and inexpensive',()=>{
 let meshes=0,triangles=0;room.traverse(o=>{if(o.isMesh){meshes++;triangles+=(o.geometry.index?.count||o.geometry.attributes.position.count)/3;}});
 assert(meshes<=24&&triangles<=900,JSON.stringify({meshes,triangles}));
 assert(room.getObjectByName('seamless epoxy laboratory floor'));
 assert(room.getObjectByName('washable rear wall'));
 assert(room.getObjectByName('freezer floor contact'));
 assert.equal(room.getObjectByName('washable rear wall').material.side,THREE.FrontSide);
 assert.equal(room.getObjectByName('seamless epoxy laboratory floor').position.y,.055);
 assert(!s.includes('new THREE.GridHelper('));
});
