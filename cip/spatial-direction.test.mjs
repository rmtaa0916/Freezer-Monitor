import test from 'node:test';
import assert from 'node:assert/strict';
import {createLightDirection,fitPoses} from './spatial-direction.mjs';
import {poses} from './coldwatch-scenes.mjs';
test('light intensity restores exactly without changing color',()=>{const lights=[{intensity:2.65,color:'white'},{intensity:2},{intensity:5,color:'alarm'}];const c=createLightDirection(lights);c.frame({index:0,progress:.5});assert.notEqual(lights[0].intensity,2.65);c.finish();assert.deepEqual(lights,[{intensity:2.65,color:'white'},{intensity:2},{intensity:5,color:'alarm'}]);c.frame({index:1,progress:.5});assert.equal(lights[0].intensity,2.65)});
test('light transitions continuous',()=>{const l={intensity:2},c=createLightDirection([l]);c.frame({index:0,progress:1});const a=l.intensity;c.frame({index:1,progress:0});assert.equal(l.intensity,a)});
test('geometry framing finite and bounded',()=>{const b={min:{x:-.5,y:0,z:-.4},max:{x:.5,y:2,z:.8}};const p=fitPoses(poses,b,.5);assert.equal(p.length,poses.length);assert.ok(p.every(x=>x.position.every(Number.isFinite)));assert.equal(fitPoses(poses,null),poses)});
