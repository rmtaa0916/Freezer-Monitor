import test from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import * as THREE from 'three';
import { WORKSPACES } from '../src/navigation/workspaces.js';
import { composeWorkspace } from '../src/navigation/camera-composition.js';
import { registerEquipmentActions, pickEquipmentAction } from '../src/hud/equipment-actions.js';

const source = readFileSync(new URL('../src/app.js', import.meta.url), 'utf8');
const noop = () => {}, gradient = () => ({ addColorStop: noop });
const context = { scale: noop, fillRect: noop, fillText: noop, createLinearGradient: gradient, createRadialGradient: gradient };
const document = { createElement: () => ({ width: 0, height: 0, getContext: () => context }) };
const start = source.indexOf('function addBox('), end = source.indexOf('function createScene()', start);
const scene = new Function('THREE', 'document', `let scene=new THREE.Scene(),quality={shadows:false},solidMeshes=[],freezer,displayCanvas,displayContext,displayTexture;function updateDisplay(){};${source.slice(start, end)};createFreezer();createObservationCamera();createLabEnvironment();return scene;`)(THREE, document);
const bounds = scene.children.filter(object => /reference exterior|freezer-facing camera rig/.test(object.name)).map(object => new THREE.Box3().setFromObject(object));

test('all equipment bounds fit every workspace at phone, tablet and desktop canvas aspects', () => {
  for (const [width, height] of [[366, 304], [588, 420], [1068, 1600], [1600, 1068], [1440, 1000], [844, 480]]) {
    for (const workspace of WORKSPACES) {
      const pose = composeWorkspace(workspace, bounds, width / height);
      const camera = new THREE.PerspectiveCamera(pose.fov, width / height, .1, 60);
      camera.position.set(...pose.position); camera.lookAt(...pose.target); camera.updateMatrixWorld(true);
      for (const box of bounds) for (const x of [box.min.x, box.max.x]) for (const y of [box.min.y, box.max.y]) for (const z of [box.min.z, box.max.z]) {
        const projected = new THREE.Vector3(x, y, z).project(camera);
        assert(Math.abs(projected.x) <= .880001 && Math.abs(projected.y) <= .880001 && Math.abs(projected.z) < 1, `${workspace.id} ${width}x${height}: ${projected.toArray()}`);
      }
      const direction = new THREE.Vector3(...workspace.position).sub(new THREE.Vector3(...workspace.target)).normalize();
      const fitted = new THREE.Vector3(...pose.position).sub(new THREE.Vector3(...pose.target)).normalize();
      assert(direction.distanceTo(fitted) < 1e-12);
      assert.deepEqual(pose.target, workspace.target);
      assert(pose.distance < 15, 'fit stays within the camera far plane and a bounded orbit');
    }
  }
});

test('fitted overview and inspection preserve unobstructed equipment ray picks in the laboratory', () => {
  const { surfaces, anchors } = registerEquipmentActions(scene);
  scene.updateMatrixWorld(true);
  for (const workspace of WORKSPACES.slice(0, 2)) for (const aspect of [1068 / 1600, 1600 / 1068]) {
    const pose = composeWorkspace(workspace, bounds, aspect), camera = new THREE.PerspectiveCamera(pose.fov, aspect, .1, 60);
    camera.position.set(...pose.position); camera.lookAt(...pose.target); camera.updateMatrixWorld(true);
    for (const [id, object] of anchors) {
      const point = object.getWorldPosition(new THREE.Vector3()).project(camera), ray = new THREE.Raycaster();
      ray.setFromCamera(new THREE.Vector2(point.x, point.y), camera);
      assert.equal(pickEquipmentAction(ray, surfaces), id, `${workspace.id}: ${id}`);
    }
  }
});

test('composition does not mutate routes or bounds and is repeatable after rotation', () => {
  const original = JSON.stringify({ bounds, routes: WORKSPACES });
  const portrait = composeWorkspace(WORKSPACES[0], bounds, 1068 / 1600);
  composeWorkspace(WORKSPACES[0], bounds, 1600 / 1068);
  assert.deepEqual(composeWorkspace(WORKSPACES[0], bounds, 1068 / 1600), portrait);
  assert.equal(JSON.stringify({ bounds, routes: WORKSPACES }), original);
});
