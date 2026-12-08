import test from 'node:test';
import assert from 'node:assert/strict';
import { wrapDeployment } from '../scripts/deployment-shell.mjs';

test('production engine is protected from HTML Service JavaScript rewriting',()=>{
 const bundle='/*! Bundled Three.js license notice */\n(()=>{window.booted="温度 —";})()';
 const sample='<html><head></head><body><a class="skip" href="#spatial-main">Skip to spatial monitor</a><div class="top-actions"><span class="chip" id="sourceChip"></span></div><script>function getFreezerDashboard(){}</script><script>'+bundle+'</script></body></html>';
 const html=wrapDeployment(sample);
 const payload=html.match(/data-encoded-length="(\d+)" data-source-length="(\d+)">([\s\S]*?)<\/div>/);
 assert.ok(payload);
 const encoded=payload[3].replace(/\s/g,'');
 const decoded=Buffer.from(encoded,'base64').toString('utf8');
 assert.equal(decoded,'window.__coldwatchBootSpatial=function(){\n'+bundle+'\n};');
 assert.equal(encoded.length,Number(payload[1]));
 assert.equal(decoded.length,Number(payload[2]));
 assert.ok(!html.includes(bundle));
 assert.ok(html.includes('getFreezerDashboard'));
 assert.ok(html.includes('id="cw-launch-spatial" disabled'));
 assert.ok(html.includes('ENGINE_SCRIPT_BLOCKED_OR_INVALID'));
 for(const script of html.matchAll(/<script>([\s\S]*?)<\/script>/g)) new Function(script[1]);
 new Function(decoded);
 assert.throws(()=>wrapDeployment('<html></html>'));
});
