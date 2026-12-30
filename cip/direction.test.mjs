import test from 'node:test';
import assert from 'node:assert/strict';
import {cameraCoordinate,visualCue,createFrameBudget,chapters} from './direction.mjs';
import {createExposureCue} from './exposure.mjs';
test('camera path preserves endpoints',()=>{assert.equal(cameraCoordinate(2,8,0,.3),2);assert.equal(cameraCoordinate(2,8,1,.3),8)});
test('chapter reveal and progress bounded',()=>{for(let i=0;i<3;i++)for(let p=0;p<=1;p+=.01){const c=visualCue(i,p,p*100,100);assert.ok(c.reveal>=0&&c.reveal<=1);assert.ok(c.progress>=0&&c.progress<=1)}});
test('first chapter initialized in metadata',()=>assert.ok(chapters[0].subtitle.length>0));
test('exposure continuity and exact restore',()=>{const r={toneMappingExposure:1.1},c=createExposureCue(r);c.frame({index:0,progress:1});const end=r.toneMappingExposure;c.frame({index:1,progress:0});assert.ok(Math.abs(end-r.toneMappingExposure)<1e-12);c.finish();assert.equal(r.toneMappingExposure,1.1)});
test('adaptive budget degrades and recovers',()=>{const b=createFrameBudget();let t=0;for(let i=0;i<10;i++)b.sample(t+=40);assert.equal(b.level,'compact');for(let i=0;i<100;i++)b.sample(t+=16);assert.equal(b.level,'full')});
