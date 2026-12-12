import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import vm from 'node:vm';
const html=fs.readFileSync(new URL('../base/Index.html',import.meta.url),'utf8');
const start=html.indexOf('function snapshotPresentation('), end=html.indexOf('\nfunction renderCamera()',start);
assert.ok(start>=0 && end>start);
const snapshotPresentation=vm.runInNewContext('('+html.slice(start,end)+')');
const now=1797069600000;
const cases=[
  [
    "recent",
    {
      "updatedAt": 1797069595000,
      "loggedAt": 1797069593000,
      "captureAt": 1797069580000,
      "latest": true,
      "matched": true,
      "clockOk": true
    },
    false,
    false,
    "Recent advisory image"
  ],
  [
    "old matched file",
    {
      "updatedAt": 1797068940000,
      "loggedAt": 1797069593000,
      "captureAt": 1797069580000,
      "latest": true,
      "matched": true,
      "clockOk": true
    },
    false,
    false,
    "Stale image"
  ],
  [
    "old receipt",
    {
      "updatedAt": 1797069595000,
      "loggedAt": 1797068940000,
      "captureAt": 1797069580000,
      "latest": true,
      "matched": true,
      "clockOk": true
    },
    false,
    false,
    "Stale image"
  ],
  [
    "old camera clock",
    {
      "updatedAt": 1797069595000,
      "loggedAt": 1797069593000,
      "captureAt": 1797068940000,
      "latest": true,
      "matched": true,
      "clockOk": true
    },
    false,
    false,
    "Stale image"
  ],
  [
    "historical actual record",
    {
      "updatedAt": 1796930204484,
      "loggedAt": 1796930202610,
      "captureAt": 1796930186000,
      "latest": true,
      "matched": true,
      "clockOk": true
    },
    false,
    false,
    "Stale image"
  ],
  [
    "future",
    {
      "updatedAt": 1797069595000,
      "loggedAt": 1797069593000,
      "captureAt": 1797069661000,
      "latest": true,
      "matched": true,
      "clockOk": true
    },
    false,
    false,
    "Image time mismatch"
  ],
  [
    "missing capture",
    {
      "updatedAt": 1797069595000,
      "loggedAt": 1797069593000,
      "captureAt": null,
      "latest": true,
      "matched": true,
      "clockOk": true
    },
    false,
    false,
    "Check image time"
  ],
  [
    "missing receipt",
    {
      "updatedAt": 1797069595000,
      "loggedAt": null,
      "captureAt": 1797069580000,
      "latest": true,
      "matched": true,
      "clockOk": true
    },
    false,
    false,
    "Check image time"
  ],
  [
    "clock not corroborated",
    {
      "updatedAt": 1797069595000,
      "loggedAt": 1797069593000,
      "captureAt": 1797069580000,
      "latest": true,
      "matched": true,
      "clockOk": false
    },
    false,
    false,
    "Check image time"
  ],
  [
    "unmatched",
    {
      "updatedAt": 1797069595000,
      "loggedAt": 1797069593000,
      "captureAt": 1797069580000,
      "latest": true,
      "matched": false,
      "clockOk": true
    },
    false,
    false,
    "Previous image"
  ],
  [
    "not latest",
    {
      "updatedAt": 1797069595000,
      "loggedAt": 1797069593000,
      "captureAt": 1797069580000,
      "latest": false,
      "matched": true,
      "clockOk": true
    },
    false,
    false,
    "Previous image"
  ],
  [
    "disconnected",
    {
      "updatedAt": 1797069595000,
      "loggedAt": 1797069593000,
      "captureAt": 1797069580000,
      "latest": true,
      "matched": true,
      "clockOk": true
    },
    true,
    false,
    "Previous image"
  ],
  [
    "demo",
    {
      "updatedAt": 1797069595000,
      "loggedAt": 1797069593000,
      "captureAt": 1797069580000,
      "latest": true,
      "matched": true,
      "clockOk": true
    },
    false,
    true,
    "Sample image"
  ],
  [
    "bad time",
    {
      "updatedAt": null,
      "loggedAt": 1797069593000,
      "captureAt": 1797069580000,
      "latest": true,
      "matched": true,
      "clockOk": true
    },
    false,
    false,
    "Image time unknown"
  ]
];
for(const [name,x,failed,demo,label] of cases) test(name,()=>{const result=snapshotPresentation(x,now,failed,demo);assert.equal(result.label,label);assert.notEqual(result.tone,'good');});
test('camera status is wired into the canonical source shell',()=>{assert.ok(html.includes("set('cameraState',cameraPresentation.label)"));assert.ok(html.includes("set('cameraNote',cameraPresentation.note)"));assert.ok(html.includes('Advisory estimate (unvalidated)'));});
