// Illustrative rear workstation. Dimensions/position retain the existing scene
// envelope (metres, Y-up, +Z toward the viewer); not measured facility CAD.
// Sculta workflow conventions: editable physical features and material groups,
// explicit scale and a batched, portable mesh. No camera/telemetry state.
import * as THREE from 'three';
import { RoundedBoxGeometry } from 'three/addons/geometries/RoundedBoxGeometry.js';
import { mergeGeometries } from 'three/addons/utils/BufferGeometryUtils.js';

export const REAR_WORKSTATION_POSITION = Object.freeze([-2.12, 0, -.97]);

export function createRearWorkstation({ metal, panel, trim, seam }) {
  const materials = { metal, panel, trim, seam };
  for (const [key, material] of Object.entries(materials)) {
    if (!material?.isMaterial) throw new TypeError('Missing workstation material: ' + key);
  }
  const root = new THREE.Group();
  root.name = 'Illustrative laboratory workstation';
  root.position.set(...REAR_WORKSTATION_POSITION);
  const batches = new Map();
  const transform = new THREE.Object3D();

  function add(name, key, input, xyz, euler = [0, 0, 0]) {
    // Normalize indexed and non-indexed meshes before merging. No per-frame
    // generation or material clones. Source geometry is freed after merge.
    const geometry = input.index ? input.toNonIndexed() : input;
    if (geometry !== input) input.dispose();
    transform.position.set(...xyz);
    transform.rotation.set(...euler);
    transform.updateMatrix();
    geometry.applyMatrix4(transform.matrix);
    if (!batches.has(key)) batches.set(key, []);
    batches.get(key).push({ name, geometry });
  }
  function solid(name, key, size, position, radius = 0) {
    const geometry = radius
      ? new RoundedBoxGeometry(...size, 2, Math.min(radius, ...size.map(v => v / 2)))
      : new THREE.BoxGeometry(...size);
    add(name, key, geometry, position);
  }
  function rod(name, key, radius, length, position, axis) {
    const rotation = axis === 'X' ? [0, 0, Math.PI / 2] : [Math.PI / 2, 0, 0];
    add(name, key, new THREE.CylinderGeometry(radius, radius, length, 12, 1, false), position, rotation);
  }

  // Real separated cabinet panels, backed shadow reveal and a recessed plinth.
  // Door swings are not modeled: the storefront remains static and decorative.
  for (const side of [-1, 1]) {
    solid('Cabinet side', 'panel', [.018, .758, .472], [side * .571, .529, -.016], .003);
  }
  solid('Cabinet back', 'panel', [1.124, .758, .018], [0, .529, -.243]);
  solid('Cabinet base', 'panel', [1.124, .020, .440], [0, .160, -.007]);
  solid('Cabinet top rail', 'panel', [1.124, .020, .440], [0, .898, -.007]);
  solid('Recessed door reveal', 'trim', [1.124, .712, .016], [0, .535, .211], .002);
  solid('Recessed toe kick', 'trim', [1.04, .102, .412], [0, .106, -.025], .003);
  solid('Lower cabinet plinth lip', 'seam', [1.10, .023, .022], [0, .159, .214], .002);
  for (const side of [-1, 1]) {
    const cx = side * .277;
    solid('Inset cabinet door', 'panel', [.536, .704, .024], [cx, .534, .240], .005);
    // Brushed stainless pull with cylindrical standoffs, not a floating box.
    for (const offset of [-.074, .074]) {
      rod('Pull standoff', 'metal', .0085, .025, [cx + offset, .790, .2645], 'Z');
    }
    rod('Stainless pull', 'metal', .009, .186, [cx, .790, .277], 'X');
  }

  // Retain the earlier 1.32 x 0.61 m worktop and rear upstand. Soft edge radii
  // catch existing room lighting without normal maps or extra material passes.
  solid('Stainless worktop', 'metal', [1.32, .048, .61], [0, .94, 0], .008);
  solid('Worktop underside return', 'metal', [1.26, .020, .559], [0, .905, -.006], .003);
  solid('Stainless rear upstand', 'metal', [1.29, .115, .035], [0, 1.013, -.28], .006);
  solid('Worktop seal', 'seam', [1.286, .009, .020], [0, .968, -.255], .002);

  const parts = [];
  try {
    for (const [key, entries] of batches) {
      const geometry = mergeGeometries(entries.map(entry => entry.geometry), false);
      if (!geometry) throw new Error('Unable to merge workstation material ' + key);
      geometry.computeBoundingBox();
      geometry.computeBoundingSphere();
      const mesh = new THREE.Mesh(geometry, materials[key]);
      mesh.name = 'Rear workstation / ' + key;
      mesh.receiveShadow = true; // match earlier lab fixtures, no new casters
      mesh.castShadow = false;
      parts.push(...entries.map(entry => entry.name));
      root.add(mesh);
    }
  } catch (error) {
    root.traverse(object => { if (object.isMesh) object.geometry.dispose(); });
    throw error;
  } finally {
    for (const entries of batches.values()) {
      for (const { geometry } of entries) geometry.dispose();
    }
  }
  root.userData.illustrative = true;
  root.userData.parts = parts;
  return root;
}
