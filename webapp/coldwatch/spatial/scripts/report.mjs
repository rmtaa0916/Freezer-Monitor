import { readFile, stat } from 'node:fs/promises';
import { resolve, dirname } from 'node:path';
import { fileURLToPath } from 'node:url';
const root = resolve(dirname(fileURLToPath(import.meta.url)), '..');
const files = ['dist/Coldwatch-Spatial.html', 'dist/apps-script/Index.html', 'dist/bundle/coldwatch-spatial.js', 'package-lock.json'];
const sizes = {};
for (const f of files) { try { sizes[f] = (await stat(resolve(root, f))).size; } catch { sizes[f] = null; } }
const three = JSON.parse(await readFile(resolve(root, 'node_modules/three/package.json'), 'utf8'));
const gsap = JSON.parse(await readFile(resolve(root, 'node_modules/gsap/package.json'), 'utf8'));
console.log(JSON.stringify({ sizes, dependencies: { three: { version: three.version, license: three.license }, gsap: { version: gsap.version, license: gsap.license }, vite: JSON.parse(await readFile(resolve(root, 'node_modules/vite/package.json'), 'utf8')).version, playwrightCore: JSON.parse(await readFile(resolve(root, 'node_modules/playwright-core/package.json'), 'utf8')).version } }, null, 2));
