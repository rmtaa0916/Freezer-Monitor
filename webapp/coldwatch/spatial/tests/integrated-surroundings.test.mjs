import test from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import * as THREE from 'three';
import { createRearWorkstation } from '../src/model/rear-workstation.js';
import { refineObservationRig, refineRoomArchitecture } from '../src/model/surrounding-architecture.js';
import { registerEquipmentActions, pickEquipmentAction } from '../src/hud/equipment-actions.js';

// Run the exact application scene-building functions, not a second fixture
// containing their geometry. A small canvas stub is enough for geometry QA;
// visual textures and actual WebGL are deliberately outside this Node test.
const app = readFileSync(new URL('../src/app.js', import.meta.url), 'utf8');
function between(a, b) {
  const start = app.indexOf(a), end = app.indexOf(b, start);
  assert.ok(start >= 0 && end > start);
  return app.slice(start, end);
}
const gradient = { addColorStop(){} };
const noop = () => {};
const ctx = new Proxy({}, { get: (o, key) => o[key] ?? (key === 'createLinearGradient' || key === 'createRadialGradient' ? () => gradient : noop) });
const document = {
  createElement(type) { assert.equal(type, 'canvas'); return { width: 0, height: 0, getContext: () => ctx }; },
  querySelector() { return null; }
};
test('actual app scene uses new surrounding modules and preserves existing camera action', () => {
  const scene = new THREE.Scene();
  const source = between('function makeSurface(', '// Reference: Haier') + between('function createObservationCamera()', 'function createScene()');
  const f = new Function('THREE', 'scene', 'document', 'quality', 'invalidate', 'createRearWorkstation', 'refineObservationRig', 'refineRoomArchitecture',
    source + ';return {createLabEnvironment,createObservationCamera};')(
    THREE, scene, document, { shadows: false }, noop, createRearWorkstation, refineObservationRig, refineRoomArchitecture
  );
  assert.match(app, /createLabEnvironment\(\);\s*createFreezer\(\);createObservationCamera\(\);queueScultaModel\(\);/);
  const room = f.createLabEnvironment();
  f.createObservationCamera();
  const rig = scene.getObjectByName('Illustrative freezer-facing camera rig');
  assert.ok(rig?.userData.surroundingRigRefined);
  assert.ok(room.userData.surroundingArchitectureRefined);
  assert.equal(room.getObjectByName('Illustrative laboratory workstation').children.length, 4);
  assert.equal(room.getObjectByName('under-counter cabinet'), undefined);
  assert.ok(room.getObjectByName('BIOBANK brushed-metal plaque'));
  assert.ok(room.getObjectByName('seamless epoxy laboratory floor'));
  assert.ok(room.getObjectByName('Sculta soft directional floor shade'));
  assert.equal(room.children.filter(o => o.isLight).length, 0);
  // The display surfaces are independent of surrounding geometry and retain
  // the same operational action IDs. Test actual camera lens ray direction.
  for (const name of ['controller face — advisory reading only','recessed controller bezel']) {
    const mesh = new THREE.Mesh(new THREE.BoxGeometry(.1,.1,.1), new THREE.MeshStandardMaterial());
    mesh.name = name; mesh.position.set(0,4,0); scene.add(mesh);
  }
  scene.updateMatrixWorld(true);
  const actions = registerEquipmentActions(scene);
  assert.equal(actions.anchors.get('camera'), rig.getObjectByName('camera shell'));
  assert.equal(actions.anchors.get('display').name, 'controller face — advisory reading only');
  const head = rig.getObjectByName('Camera concept');
  const start = head.localToWorld(new THREE.Vector3(0,.03,.30));
  const target = head.localToWorld(new THREE.Vector3(0,.03,.10));
  const ray = new THREE.Raycaster(start, target.sub(start).normalize(), 0, .25);
  assert.equal(pickEquipmentAction(ray, actions.surfaces), 'camera');
  // No extra telemetry/action destination or per-frame animation was added.
  const actionable = new Set(actions.surfaces.map(o => o.userData.hotspot).filter(Boolean));
  assert.deepEqual(actionable, new Set(['camera','display']));
});
