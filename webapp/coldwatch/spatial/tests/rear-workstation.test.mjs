import test from 'node:test';
import assert from 'node:assert/strict';
import * as THREE from 'three';
import { createRearWorkstation, REAR_WORKSTATION_POSITION } from '../src/model/rear-workstation.js';

test('workstation retains room fit, complete details and low-cost static meshes', () => {
  const materials = Object.fromEntries(['metal', 'panel', 'trim', 'seam']
    .map(key => [key, new THREE.MeshStandardMaterial()]));
  const room = createRearWorkstation(materials);
  assert.equal(room.userData.illustrative, true);
  assert.deepEqual(room.position.toArray(), REAR_WORKSTATION_POSITION);
  assert.equal(room.children.length, 4, 'one draw mesh per shared material');
  assert.deepEqual(new Set(room.children.map(mesh => mesh.material)), new Set(Object.values(materials)));
  const parts = room.userData.parts;
  for (const name of ['Inset cabinet door','Pull standoff','Stainless pull','Stainless worktop','Recessed toe kick','Stainless rear upstand']) {
    assert.ok(parts.includes(name), name);
  }
  assert.equal(parts.filter(x => x === 'Inset cabinet door').length, 2);
  assert.equal(parts.filter(x => x === 'Pull standoff').length, 4);
  let triangles = 0;
  for (const mesh of room.children) {
    assert.equal(mesh.castShadow, false);
    assert.equal(mesh.receiveShadow, true);
    const g = mesh.geometry;
    const p = g.getAttribute('position'), n = g.getAttribute('normal'), uv = g.getAttribute('uv');
    assert.ok(p.count > 0 && n.count === p.count && uv.count === p.count);
    assert.ok([...p.array, ...n.array, ...uv.array].every(Number.isFinite));
    assert.equal(g.index, null);
    assert.equal(p.count % 3, 0);
    triangles += p.count / 3;
    assert.ok(g.boundingBox && g.boundingSphere && Number.isFinite(g.boundingSphere.radius));
  }
  const bounds = new THREE.Box3().setFromObject(room);
  const size = bounds.getSize(new THREE.Vector3());
  assert.ok(Math.abs(size.x - 1.32) < 1e-5);
  assert.ok(Math.abs(size.z - .61) < 1e-5);
  assert.ok(Math.abs(bounds.min.y - .055) < 1e-5);
  assert.ok(Math.abs(bounds.max.y - 1.0705) < 1e-5);
  assert.ok(bounds.max.z <= -.665 + 1e-5);
  assert.ok(triangles <= 10000, 'small static geometry budget');
  console.log('Rear workstation: ' + triangles + ' triangles, ' + room.children.length + ' meshes');
  room.traverse(object => { if (object.isMesh) object.geometry.dispose(); });
  for (const material of Object.values(materials)) material.dispose();
});
test('missing material fails before any mesh generation', () => {
  assert.throws(() => createRearWorkstation({}), /Missing workstation material/);
});
