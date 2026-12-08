import test from 'node:test';
import assert from 'node:assert/strict';
import {WORKSPACES} from '../src/navigation/workspaces.js';
import {chooseQuality} from '../src/performance/quality.js';
import {readFileSync} from 'node:fs';
test('closer hero framing, bounded high-DPR canvas sampling',()=>{
 const w=WORKSPACES[0];assert(Math.hypot(...w.position.map((v,i)=>v-w.target[i]))<4.5);
 const q=chooseQuality({width:640,height:420,dpr:2.5,memory:8});assert.equal(q.pixelRatio,2);
 const big=chooseQuality({width:1800,height:1600,dpr:3,memory:8});assert(big.pixelRatio**2*1800*1600<=4000001);
 assert.equal(chooseQuality({width:640,height:420,dpr:3,memory:4}).pixelRatio,1.3);
});
test('camera concept is separate from unchanged freezer geometry and overview uses shared image renderer',()=>{
 const s=readFileSync(new URL('../src/app.js',import.meta.url),'utf8');
 assert.match(s,/createFreezer\(\);createObservationCamera\(\)/);
 assert.match(s,/head\.lookAt\(new THREE.Vector3\(-\.09,1\.36,\.494\)\)/);
 assert.match(s,/function renderOverview\(\)[\s\S]*?renderSavedCamera\(\)/);
});
