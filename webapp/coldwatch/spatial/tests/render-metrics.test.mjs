import test from 'node:test';
import assert from 'node:assert/strict';
import {createRenderMetrics} from '../src/performance/render-metrics.js';
test('idle gaps and paused intervals are excluded from animation statistics',()=>{
 const m=createRenderMetrics();
 m.record(0,3);m.record(16,20);m.record(5000,5004);m.record(5017,5022);m.pause();m.record(7000,7002);
 const v=m.snapshot();assert.equal(v.renderedFrames,5);assert.equal(v.frameCount,2);assert.equal(v.idleGapsExcluded,1);assert.equal(v.p95Ms,16);assert.equal(v.renderCpuSamples,5);
});
test('metrics are bounded and count actual completed frames',()=>{
 const m=createRenderMetrics(3);for(let i=0;i<10;i++)m.record(i*16,i*16+3);
 m.record(NaN,0);assert.equal(m.snapshot().renderedFrames,10);assert.equal(m.snapshot().frameCount,3);assert.equal(m.snapshot().renderCpuSamples,3);
});
