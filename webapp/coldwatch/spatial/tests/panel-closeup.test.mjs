import test from 'node:test';import assert from 'node:assert/strict';import {readFileSync} from 'node:fs';
const s=readFileSync(new URL('../src/app.js',import.meta.url),'utf8');
test('dedicated panel close-up preserves model and uses dynamic zoom limits',()=>{
assert.match(s,/id="cw-panel-closeup"/);assert.match(s,/controller face — advisory reading only/);
assert.match(s,/controls\.minDistance=\.28/);assert.match(s,/camera\.near=\.025/);
assert.match(s,/Math\.max\(controls\.minDistance, spherical\.radius \* \.88\)/);
assert.match(s,/Math\.min\(controls\.maxDistance, spherical\.radius \* 1\.12\)/);
assert.match(s,/camera\.near=\.1/);assert.match(s,/if\(panelCloseup\)\{setPanelCloseup\(false/);
});
