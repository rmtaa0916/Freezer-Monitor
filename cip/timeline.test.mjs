import test from 'node:test';
import assert from 'node:assert/strict';
import {createCIP} from './timeline.mjs';
let queue=new Map(),seq=0;
globalThis.requestAnimationFrame=fn=>{queue.set(++seq,fn);return seq};
globalThis.cancelAnimationFrame=id=>queue.delete(id);
function tick(t){const batch=[...queue.values()];queue.clear();batch.forEach(fn=>fn(t))}
function setup(extra={}){queue.clear();const exits=[];const cip=createCIP({scenes:[{duration:100}],onEnter:e=>exits.push(e),...extra});return {cip,exits}}
test('waits for actual readiness',()=>{const {cip,exits}=setup();cip.start();tick(0);tick(100);assert.equal(cip.state,'waiting');cip.setReady();assert.equal(exits[0].reason,'complete')});
test('skip is idempotent',()=>{const {cip,exits}=setup();cip.start();cip.skip();cip.skip();assert.equal(exits.length,1);assert.equal(queue.size,0)});
test('urgent bypass',()=>{const {cip,exits}=setup({urgent:true});cip.start();assert.equal(exits[0].reason,'urgent')});
test('reduced motion bypass',()=>{const {cip,exits}=setup({reducedMotion:true});cip.start();assert.equal(exits[0].reason,'reduced-motion')});
test('pause excludes hidden time',()=>{const {cip}=setup();cip.start();tick(0);tick(20);cip.pause();cip.resume();tick(5000);assert.equal(cip.state,'running');tick(5080);assert.equal(cip.state,'waiting')});
test('frame error fails open',()=>{const {cip,exits}=setup({onFrame(){throw Error('fixture')}});cip.start();tick(0);assert.equal(exits[0].reason,'error');assert.equal(queue.size,0)});
