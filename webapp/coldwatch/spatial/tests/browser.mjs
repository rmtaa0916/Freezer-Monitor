import { chromium } from 'playwright-core';
import { mkdir } from 'node:fs/promises';
import { fileURLToPath, pathToFileURL } from 'node:url';
import { dirname, resolve } from 'node:path';

const root = resolve(dirname(fileURLToPath(import.meta.url)), '..');
const artifact = resolve(root, 'dist/Coldwatch-Spatial.html');
const evidence = resolve(root, 'evidence/screenshots');
await mkdir(evidence, { recursive: true });
const browser = await chromium.launch({ executablePath: '/usr/bin/chromium', headless: true, args: ['--no-sandbox', '--disable-dev-shm-usage', '--enable-webgl', '--use-gl=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
const failures = [];
const capture = async (name, viewport, options = {}) => {
  const context = await browser.newContext({ viewport, deviceScaleFactor: options.dpr || 1, isMobile: !!options.mobile, hasTouch: !!options.mobile, reducedMotion: options.reducedMotion ? 'reduce' : 'no-preference' });
  const page = await context.newPage();
  page.on('pageerror', error => failures.push(`${name}: ${error.message}`));
  page.on('console', message => { if (message.type() === 'error' && !/GPU stall|WebGL/.test(message.text())) failures.push(`${name} console: ${message.text()}`); });
  await page.goto(pathToFileURL(artifact).href, { waitUntil: 'domcontentloaded' });
  await page.waitForFunction(() => window.__COLDWATCH_SPATIAL__ && window.__COLDWATCH_SPATIAL__.getQuality);
  await page.waitForFunction(() => ['ready', 'fallback', 'lost'].includes(document.querySelector('#cw-spatial').dataset.renderer));
  await page.waitForTimeout(250);
  return { context, page };
};

try {
  const { context, page } = await capture('desktop', { width: 1440, height: 1000 }, { dpr: 1.25 });
  const initial = await page.evaluate(() => {
    const gl = document.querySelector('.cw-canvas').getContext('webgl2');
    return { title: document.title, workspace: window.__COLDWATCH_SPATIAL__.getWorkspace(), renderer: document.querySelector('#cw-spatial').dataset.renderer, fallbackVisible: !document.querySelector('.cw-webgl-fallback').hidden, gl: !!gl, contextLost: gl?.isContextLost() ?? true, sample: document.querySelector('#cw-value').textContent, alert: document.querySelector('#cw-reading-state').textContent };
  });
  if (initial.workspace !== 'overview' || initial.sample === '—') throw new Error(`Offline synthetic bootstrap failed: ${JSON.stringify(initial)}`);
  if (initial.renderer === 'ready' && initial.gl && !initial.contextLost) {
    await page.evaluate(() => window.__COLDWATCH_SPATIAL__.captureFrame());
    await page.waitForTimeout(80);
  }
  await page.screenshot({ path: resolve(evidence, 'coldwatch-spatial-desktop-overview.png'), fullPage: true });

  for (const id of ['inspect', 'telemetry', 'alerts', 'replay', 'overview']) {
    await page.locator(`[data-workspace="${id}"]`).click();
    await page.waitForFunction(id => window.__COLDWATCH_SPATIAL__.getWorkspace() === id, id);
    await page.waitForTimeout(90);
  }
  await page.locator('[data-workspace="inspect"]').click();
  await page.locator('.cw-hotspot-list button[data-hotspot="door"]').click();
  await page.waitForTimeout(100);
  await page.locator('[data-workspace="telemetry"]').click();
  const chartPoints = await page.locator('.cw-chart circle[data-row-time]').count();
  if (!chartPoints) throw new Error('Spatial history chart has no selectable observations');
  await page.locator('.cw-chart circle[data-row-time]').nth(4).click({ force: true });
  await page.locator('[data-workspace="replay"]').click();
  await page.locator('[data-replay="next"]').click();
  await page.locator('[data-replay="toggle"]').click();
  await page.waitForTimeout(1300);
  await page.locator('[data-replay="toggle"]').click();
  await page.waitForTimeout(150);
  await page.screenshot({ path: resolve(evidence, 'coldwatch-spatial-desktop-replay.png'), fullPage: true });

  let before = null, after = null;
  if (initial.renderer === 'ready' && initial.gl && !initial.contextLost) {
    const canvas = page.locator('.cw-canvas');
    before = await page.evaluate(() => window.__COLDWATCH_SPATIAL_PERF__?.frameCount || 0);
    const box = await canvas.boundingBox();
    await page.mouse.move(box.x + box.width * .46, box.y + box.height * .48);
    await page.mouse.down(); await page.mouse.move(box.x + box.width * .51, box.y + box.height * .51, { steps: 5 }); await page.mouse.up();
    await page.waitForTimeout(150);
    after = await page.evaluate(() => window.__COLDWATCH_SPATIAL__.performanceSnapshot());
    if (after.triangles === null || after.drawCalls === null) throw new Error(`WebGL performance instrumentation missing: ${JSON.stringify(after)}`);
  }
  await page.getByRole('button', { name: '2D MONITOR', exact: true }).click();
  await page.waitForFunction(() => document.body.classList.contains('cw-2d-mode'));
  if (!(await page.locator('#value').isVisible())) throw new Error('2D fallback dashboard is not visible');
  const downloadWait = page.waitForEvent('download');
  await page.locator('#export').click();
  const download = await downloadWait;
  if (!/freezer-demo\.csv/.test(download.suggestedFilename())) throw new Error(`Unexpected offline export name: ${download.suggestedFilename()}`);
  await page.screenshot({ path: resolve(evidence, 'coldwatch-spatial-desktop-2d-fallback.png'), fullPage: true });
  await page.locator('#cw-2d').click();
  await page.waitForFunction(() => !document.body.classList.contains('cw-2d-mode'));
  await context.close();

  for (const [name, viewport, opts] of [
    ['tablet-landscape', { width: 1024, height: 768 }, { dpr: 1.25 }],
    ['tablet-portrait', { width: 1200, height: 1600 }, { dpr: 1.25, reducedMotion: true }],
    ['xiaomi-pad-8-pro-landscape', { width: 1600, height: 1068 }, { dpr: 2 }],
    ['xiaomi-pad-8-pro-portrait', { width: 1068, height: 1600 }, { dpr: 2, reducedMotion: true }],
    ['mobile', { width: 390, height: 844 }, { dpr: 2, mobile: true }],
    ['infinix-gt-50-pro', { width: 612, height: 1360 }, { dpr: 2, mobile: true }],
  ]) {
    const state = await capture(name, viewport, opts);
    const layout = await state.page.evaluate(() => ({ width: innerWidth, scrollWidth: document.documentElement.scrollWidth, panel: document.querySelector('.cw-panel').getBoundingClientRect().toJSON(), stage: document.querySelector('.cw-stage').getBoundingClientRect().toJSON(), workspaceCount: document.querySelectorAll('.cw-workspace').length }));
    if (layout.scrollWidth > layout.width + 1 || layout.workspaceCount !== 5) throw new Error(`${name} layout overflow or missing workspace: ${JSON.stringify(layout)}`);
    if (opts.reducedMotion && !(await state.page.evaluate(() => matchMedia('(prefers-reduced-motion: reduce)').matches))) throw new Error('Reduced-motion preference was not applied');
    if (opts.mobile) {
      const nav = await state.page.locator('[data-workspace="inspect"]').boundingBox();
      await state.page.touchscreen.tap(nav.x + nav.width / 2, nav.y + nav.height / 2);
      await state.page.waitForFunction(() => window.__COLDWATCH_SPATIAL__.getWorkspace() === 'inspect');
    }
    await state.page.screenshot({ path: resolve(evidence, `coldwatch-spatial-${name}.png`), fullPage: true });
    await state.context.close();
  }

  const fallbackContext = await browser.newContext({ viewport: { width: 1280, height: 800 } });
  await fallbackContext.addInitScript(() => {
    const original = HTMLCanvasElement.prototype.getContext;
    HTMLCanvasElement.prototype.getContext = function(type, ...args) { if (type === 'webgl2' || type === 'webgl') return null; return original.call(this, type, ...args); };
  });
  const fallbackPage = await fallbackContext.newPage();
  const fallbackErrors = [];
  fallbackPage.on('pageerror', error => fallbackErrors.push(error.message));
  await fallbackPage.goto(pathToFileURL(artifact).href, { waitUntil: 'domcontentloaded' });
  await fallbackPage.waitForFunction(() => !document.querySelector('.cw-webgl-fallback').hidden);
  await fallbackPage.locator('.cw-canvas').focus(); await fallbackPage.keyboard.press('ArrowLeft');
  await fallbackPage.locator('[data-cam="zoom-in"]').click();
  await fallbackPage.getByRole('button', { name: 'OPEN 2D MONITOR' }).click();
  await fallbackPage.waitForFunction(() => document.body.classList.contains('cw-2d-mode'));
  if (!(await fallbackPage.locator('#value').isVisible())) throw new Error('WebGL unsupported fallback did not expose the monitoring UI');
  if (fallbackErrors.length) throw new Error(`WebGL fallback keyboard/control errors: ${fallbackErrors.join(' | ')}`);
  await fallbackPage.screenshot({ path: resolve(evidence, 'coldwatch-spatial-webgl-unavailable.png'), fullPage: true });
  await fallbackContext.close();

  const appContext = await browser.newContext({ viewport: { width: 1365, height: 900 } });
  await appContext.addInitScript(() => {
    const now = Date.now();
    const observations = [
      { time: now - 120000, value: 84, visibility: 'AVAILABLE_ADVISORY', events: [], reason: 'SYNTHETIC' },
      { time: now - 120000, value: null, visibility: 'RECOVERING', events: ['RECOVERED'], reason: 'SYNTHETIC' },
      { time: now - 60000, value: null, visibility: 'TEMPORARILY_UNAVAILABLE', events: ['MONITORING_LOST'], reason: 'SYNTHETIC' },
      { time: now, value: 82, visibility: 'AVAILABLE_ADVISORY', events: [], reason: 'SYNTHETIC' },
    ];
    window.__fixtureDashboard = { version: 1, generatedAt: now, threshold: 83, intervalMinutes: 5, rows: observations, snapshot: null, source: 'synthetic-browser-test', truncated: false };
    const runner = { ok: null, fail: null, withSuccessHandler(fn) { this.ok = fn; return this; }, withFailureHandler(fn) { this.fail = fn; return this; }, getFreezerDashboard() { queueMicrotask(() => this.ok(window.__fixtureDashboard)); } };
    window.google = { script: { run: runner } };
  });
  const appPage = await appContext.newPage();
  const appErrors = [];
  appPage.on('pageerror', error => appErrors.push(error.message));
  await appPage.goto(pathToFileURL(resolve(root, 'dist/apps-script/Index.html')).href, { waitUntil: 'domcontentloaded' });
  await appPage.waitForFunction(() => window.__COLDWATCH_SPATIAL__ && document.querySelector('#cw-value').textContent === '82');
  const contract = await appPage.evaluate(() => ({ syntheticBootFlag: !!window.__COLDWATCH_DEMO__, value: document.querySelector('#cw-value').textContent, threshold: document.querySelector('#cw-panel-content').innerText.includes('83 or lower'), rows: window.__COLDWATCH_SPATIAL__.getQuality().name, points: document.querySelectorAll('.cw-chart circle[data-row-index]').length }));
  if (contract.syntheticBootFlag || contract.value !== '82' || !contract.threshold || contract.points !== 2) throw new Error(`Apps Script bridge fixture did not preserve dashboard semantics: ${JSON.stringify(contract)}`);
  await appPage.evaluate(() => {
    window.dispatchEvent(new CustomEvent('cw:dashboard', { detail: { data: window.__fixtureDashboard, failed: true, health: { name: 'Connection lost', tone: 'bad', detail: 'Last saved readings may be outdated.', current: false } } }));
  });
  if (await appPage.locator('#cw-value').textContent() !== '—') throw new Error('Connection loss did not suppress the current spatial reading');
  await appPage.evaluate(() => {
    const data = { ...window.__fixtureDashboard, threshold: 85, rows: [...window.__fixtureDashboard.rows.slice(0, 3), { ...window.__fixtureDashboard.rows[3], value: 84 }] };
    window.dispatchEvent(new CustomEvent('cw:dashboard', { detail: { data, failed: false, health: { name: 'Check freezer', tone: 'bad', detail: 'Configured setting reached.', current: true } } }));
  });
  if (await appPage.locator('#cw-value').textContent() !== '84') throw new Error('Recovery update did not show the exact advisory digits');
  await appPage.locator('[data-workspace="inspect"]').click();
  if (!(await appPage.getByText('No saved image', { exact: true }).isVisible())) throw new Error('Missing snapshot state was not shown in Inspect');
  if (appErrors.length) throw new Error(`Apps Script fixture browser errors: ${appErrors.join(' | ')}`);
  await appContext.close();

  console.log(JSON.stringify({ initial, webglPerformance: initial.renderer === 'ready' && initial.gl && !initial.contextLost ? { frameIntervalsBefore: before, ...after } : 'Unavailable: headless Chromium did not retain a WebGL context; accessible fallback tested', chartPoints, appsScriptFixture: contract, screenshots: ['desktop-overview', 'desktop-replay', 'desktop-2d-fallback', 'tablet-landscape', 'tablet-portrait', 'xiaomi-pad-8-pro-landscape', 'xiaomi-pad-8-pro-portrait', 'mobile', 'infinix-gt-50-pro', 'webgl-unavailable'], consoleErrors: failures }, null, 2));
  if (failures.length) throw new Error(`${failures.length} browser errors: ${failures.join(' | ')}`);
} finally { await browser.close(); }
