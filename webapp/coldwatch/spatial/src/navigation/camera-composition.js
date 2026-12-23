import { PerspectiveCamera, Vector3 } from 'three';

// Fit the equipment without changing the route's viewing direction or target.
// Bounds are cached after scene construction; this runs only on navigation/resize.
export function composeWorkspace(workspace, bounds, aspect, margin = workspace.id === 'overview' && aspect >= 1.2 ? .94 : .88) {
  // More prominent overview framing on landscape screens. The physical
  // model is not rescaled; the same fitted bounds (incl. open doors) stay visible.
  const fov = workspace.id === 'inspect' ? 33 : workspace.id === 'overview' ? (aspect >= 1.2 ? 36 : 39) : 38;
  const target = new Vector3(...workspace.target);
  const camera = new PerspectiveCamera(fov, Math.max(.1, aspect), .1, 60);
  camera.position.set(...workspace.position);
  camera.lookAt(target); camera.updateMatrixWorld(true);
  const right = new Vector3().setFromMatrixColumn(camera.matrixWorld, 0);
  const up = new Vector3().setFromMatrixColumn(camera.matrixWorld, 1);
  const back = camera.position.clone().sub(target).normalize();
  const tanY = Math.tan(fov * Math.PI / 360) * margin;
  const tanX = tanY * camera.aspect;
  let distance = camera.position.distanceTo(target);
  for (const box of bounds) {
    if (box.isEmpty()) continue;
    for (const x of [box.min.x, box.max.x]) for (const y of [box.min.y, box.max.y]) for (const z of [box.min.z, box.max.z]) {
      const point = new Vector3(x, y, z).sub(target), depth = point.dot(back);
      distance = Math.max(distance, depth + Math.abs(point.dot(right)) / tanX, depth + Math.abs(point.dot(up)) / tanY);
    }
  }
  return { position: target.clone().addScaledVector(back, distance).toArray(), target: [...workspace.target], fov, distance };
}
