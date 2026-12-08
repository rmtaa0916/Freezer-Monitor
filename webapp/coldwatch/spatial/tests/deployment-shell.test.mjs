import test from 'node:test';
import assert from 'node:assert/strict';
import { wrapDeployment } from '../scripts/deployment-shell.mjs';

test('production wrapper defers the engine without changing the RPC',()=>{
 const sample='<html><head></head><body><a class="skip" href="#spatial-main">Skip to spatial monitor</a><div class="top-actions"><span class="chip" id="sourceChip"></span></div><script>function getFreezerDashboard(){}</script><script>/*! Bundled Three.js license notice */\n(()=>{window.booted=true})()</script></body></html>';
 const html=wrapDeployment(sample);
 assert.ok(html.includes('id="cw-launch-spatial"'));
 assert.ok(html.includes('window.__coldwatchBootSpatial=function(){'));
 assert.ok(html.includes('getFreezerDashboard'));
 assert.ok(html.includes('window.booted=true'));
 assert.ok(html.includes('body:not(.cw-spatial-enabled) .legacy-shell'));
 assert.throws(()=>wrapDeployment('<html></html>'));
});
