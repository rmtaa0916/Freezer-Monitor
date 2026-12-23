import { mkdir, readFile, writeFile, stat } from 'node:fs/promises';
import { resolve, dirname } from 'node:path';
import { fileURLToPath } from 'node:url';
import { gzipSync } from 'node:zlib';
import { wrapDeployment } from './deployment-shell.mjs';
import { injectTriage } from './triage-shell.mjs';
import { injectAmbient } from './ambient-shell.mjs';

const here = dirname(fileURLToPath(import.meta.url));
const root = resolve(here, '..');
const webapp = resolve(root, '..');
const dist = resolve(root, 'dist');
// Keep the reviewed legacy dashboard shell separate from the generated Apps
// Script entry point. The repository's webapp/coldwatch/Index.html is the
// deployable artifact and is overwritten by this build.
const source = await readFile(resolve(root, 'base/Index.html'), 'utf8');
const bundlePath = resolve(dist, 'bundle/coldwatch-spatial.js');
const compiledBundle = await readFile(bundlePath, 'utf8');
const css = await readFile(resolve(dist, 'bundle/coldwatch-spatial.css'), 'utf8');
const preserveEngine = process.argv.includes('--preserve-engine');
const existing = preserveEngine ? await readFile(resolve(webapp, 'Index.html'), 'utf8') : null;
let bundle = compiledBundle;
if (!preserveEngine) {
const threeLicense = await readFile(resolve(root, 'node_modules/three/LICENSE'), 'utf8');
const gsapSource = await readFile(resolve(root, 'node_modules/gsap/dist/gsap.min.js'), 'utf8');
const gsapLicenseNotice = gsapSource.match(/^\/\*!([\s\S]*?)\*\//)?.[0];
if (!gsapLicenseNotice || !threeLicense.includes('The MIT License')) throw new Error('Expected bundled dependency license notices are missing');
const licensedBundle = `/*! Bundled Three.js license notice\n${threeLicense}\n*/\n${gsapLicenseNotice}\n${compiledBundle}`;
await writeFile(bundlePath, licensedBundle);
bundle = licensedBundle;
}

function makePage({ demo }) {
  let html = source;
  const required = [
    ['<body>', '<body><div id="cw-spatial" class="cw-spatial-app" aria-label="Coldwatch spatial dashboard"></div>'],
    ['<a class="skip" href="#main">Skip to dashboard</a>', '<a class="skip" href="#spatial-main">Skip to spatial monitor</a>'],
    ['<div class="console">', '<div class="console legacy-shell">'],
    ['const demo=!!window.__COLDWATCH_PREVIEW_FRAME__;', 'const demo=!!window.__COLDWATCH_DEMO__||!!window.__COLDWATCH_PREVIEW_FRAME__;'],
    ['else cancelReadingMotion()}', "else cancelReadingMotion();window.dispatchEvent(new CustomEvent('cw:dashboard',{detail:{data,failed,health:h}}))}"],
    ['window.addEventListener(\'resize\',renderChart);', "window.__coldwatchSpatialGetState=()=>{const rows=data?.rows||[],latest=rows.at(-1),health=healthFor(latest,Date.now(),data?.threshold??79,failed);return{data,failed,health}};window.__coldwatchRenderLegacy=renderLegacyDetails;window.addEventListener('resize',()=>{if(legacyVisible())renderChart()});"],
  ];
  for (const [needle, replacement] of required) {
    if (!html.includes(needle)) throw new Error(`Expected integration anchor missing: ${needle.slice(0, 80)}`);
    html = html.replace(needle, replacement);
  }
  const chartPointAnchor = "let dot=svg('circle',{cx:px(r.time)";
  if (!html.includes(chartPointAnchor)) throw new Error('Expected existing chart point renderer anchor missing');
  html = html.replace(chartPointAnchor, "let dot=svg('circle',{'data-row-index':data?.rows?.indexOf(r)??-1,cx:px(r.time)");
  html = html.replace('</head>', () => `<style id="cw-spatial-styles">${css}</style></head>`);
  if (demo) html = html.replace('</head>', () => '<script>window.__COLDWATCH_DEMO__=true;</script></head>');
  // Replace through a callback so `$&`, `$'`, and `$\`` inside minified Three.js
  // are not expanded as String.replace substitution tokens.
  const inlineBundle = bundle.replace(/<\/script/gi, '<\\/script');
  html = html.replace('</body>', () => `<script>${inlineBundle}</script></body>`);
  return injectAmbient(injectTriage(demo ? html : wrapDeployment(html)));
}

await mkdir(resolve(dist, 'apps-script'), { recursive: true });
const demoPage = makePage({ demo: true });
const productionPage = makePage({ demo: false });
if (preserveEngine) {
  const payload = x => x.match(/<div id="cw-engine-payload"[^>]*>[\s\S]*?<\/div>/)?.[0];
  if (!payload(existing) || payload(existing) !== payload(productionPage)) throw new Error('Protected main engine differs; refusing generated writes');
}

await writeFile(resolve(dist, 'Coldwatch-Spatial.html'), demoPage);
await writeFile(resolve(dist, 'apps-script/Index.html'), productionPage);
await writeFile(resolve(webapp, 'Index.html'), productionPage);
const offlineSize = (await stat(resolve(dist, 'Coldwatch-Spatial.html'))).size;
const appsSize = (await stat(resolve(dist, 'apps-script/Index.html'))).size;
const bundleSize = (await stat(bundlePath)).size;
const cssSize = Buffer.byteLength(css);
const offlineHtml = await readFile(resolve(dist, 'Coldwatch-Spatial.html'));
const appsScriptHtml = await readFile(resolve(dist, 'apps-script/Index.html'));
const sizes = { offlineHtmlBytes: offlineSize, offlineHtmlGzipBytes: gzipSync(offlineHtml).byteLength, appsScriptHtmlBytes: appsSize, appsScriptHtmlGzipBytes: gzipSync(appsScriptHtml).byteLength, spatialBundleBytes: bundleSize, embeddedCssBytes: cssSize };
await writeFile(resolve(dist, 'build-report.json'), JSON.stringify({ generatedAt: new Date().toISOString(), ...sizes, threeVersion: JSON.parse(await readFile(resolve(root, 'node_modules/three/package.json'), 'utf8')).version, note: 'Production Apps Script HTML is a single self-contained file. Size is measured; Google does not publish an individual HTML source-size limit.' }, null, 2) + '\n');
console.log(JSON.stringify(sizes, null, 2));
