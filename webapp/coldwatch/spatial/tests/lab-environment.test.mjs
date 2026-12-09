import test from 'node:test';
import assert from 'node:assert/strict';
import * as THREE from 'three';
import {readFileSync} from 'node:fs';
const s=readFileSync(new URL('../src/app.js',import.meta.url),'utf8');
const start=s.indexOf('function makeSurface('),end=s.indexOf('function createScene()',start);
const logo={complete:true,naturalWidth:200,naturalHeight:200};const draws=[];
const ctx={scale(x,y){assert.equal(x,1.25);assert.equal(y,1.25);},drawImage(...args){draws.push(args)},createLinearGradient:()=>({addColorStop(){}}),fillText(){},createRadialGradient:()=>({addColorStop(){}}),fillRect(){}};
const document={querySelector:()=>logo,createElement:()=>({width:0,height:0,getContext:()=>ctx})};
const room=new Function('THREE','document','let scene=new THREE.Scene();'+s.slice(start,end)+';return createLabEnvironment();')(THREE,document);
test('grounded laboratory room is static and inexpensive',()=>{
 let meshes=0,triangles=0;room.traverse(o=>{if(o.isMesh){meshes++;triangles+=(o.geometry.index?.count||o.geometry.attributes.position.count)/3;}});
 assert(meshes<=38&&triangles<=900,JSON.stringify({meshes,triangles}));
 assert(room.getObjectByName('seamless epoxy laboratory floor'));
 assert(room.getObjectByName('washable rear wall'));
 assert(room.getObjectByName('freezer floor contact'));
 assert(room.getObjectByName('BIOBANK brushed-metal plaque'));
 const face=room.getObjectByName('BIOBANK lettering and mounting detail');assert.equal(face.material.map.image.width,1920);assert.equal(face.material.map.image.height,800);assert.equal(face.userData.hotspot,undefined);
 assert(room.getObjectByName('side observation glass'));assert(room.getObjectByName('rear service door'));
 assert.equal(room.getObjectByName('washable rear wall').material.side,THREE.FrontSide);
 assert.equal(room.getObjectByName('seamless epoxy laboratory floor').position.y,.055);
 assert(!s.includes('new THREE.GridHelper('));
});

test('original emblem centered above institution',()=>{assert.equal(draws.length,1);const [img,x,y,w,h]=draws[0];assert.equal(img,logo);assert.equal(x+w/2,768);assert.equal(h,310);assert(y+h<418);assert.equal(ctx.imageSmoothingEnabled,true);assert.equal(ctx.imageSmoothingQuality,'high');});
