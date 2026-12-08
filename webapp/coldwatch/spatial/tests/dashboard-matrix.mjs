import { chromium } from 'playwright-core';
import { readFile } from 'node:fs/promises';
import { dirname, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';

const root = resolve(dirname(fileURLToPath(import.meta.url)), '..');
const artifact = await readFile(resolve(root, 'dist/apps-script/Index.html'), 'utf8');
const mock = `(() => {
  const now=Date.now();
  const row=(age,value,visibility='AVAILABLE_ADVISORY')=>({time:now-age*60000,clock:null,age:10.2,capture:'INTEGRATED_CHECK_COMPLETE',alignment:'ALIGNMENT_OK',score:.99,visibility,value,revision:1,events:[],reason:'NO_ERROR'});
  const cases={normal:[row(0,82)],critical:[row(0,79)],recovering:[row(0,null,'RECOVERING')],unavailable:[row(0,null,'TEMPORARILY_UNAVAILABLE')],delayed:[row(11,82)],stale:[row(16,82)],future:[row(-2,82)],empty:[],error:[]};
  window.__cwSmoke={state:'normal',requests:0};
  function runner(ok,fail){return {withSuccessHandler:f=>runner(f,fail),withFailureHandler:f=>runner(ok,f),getFreezerDashboard(){window.__cwSmoke.requests++;queueMicrotask(()=>{const s=window.__cwSmoke.state;if(s==='error'){fail(new Error('DASHBOARD_ACCESS_DENIED'));return;}ok({version:1,generatedAt:now,threshold:79,intervalMinutes:5,source:'synthetic-test',rows:cases[s]});});}};}
  window.google={script:{run:runner()}};
})();`;
const fixture = artifact.replace('<head>', `<head><script>const originalContext=HTMLCanvasElement.prototype.getContext;HTMLCanvasElement.prototype.getContext=function(t,...a){return /^webgl/.test(t)?null:originalContext.call(this,t,...a)};${mock}</script>`);
const expected = {
  normal: ['Available', '−82°C', 'good'], critical: ['Check freezer', '−79°C', 'bad'],
  recovering: ['Reading unavailable', '—', 'warn'], unavailable: ['Reading unavailable', '—', 'warn'],
  delayed: ['Update delayed', '—', 'warn'], stale: ['No recent readings', '—', 'bad'],
  future: ['Time mismatch', '—', 'warn'], empty: ['Waiting for reading', '—', 'warn'],
  error: ['Connection lost', '—', 'bad'],
};
const textEquals = async (locator, expectedText, label) => {
  const actual = (await locator.textContent())?.trim();
  if (actual !== expectedText) throw new Error(`${label}: expected ${JSON.stringify(expectedText)}, got ${JSON.stringify(actual)}`);
};
const browser = await chromium.launch({ executablePath: '/usr/bin/chromium', headless: true, args: ['--no-sandbox','--disable-gpu','--disable-dev-shm-usage'] });
let casesPassed = 0; const allErrors = [];
try {
  for (const width of [360, 768, 1024, 1440]) for (const theme of ['light', 'dark']) for (const motion of ['no-preference', 'reduce']) {
    const context = await browser.newContext({ viewport: { width, height: 900 }, reducedMotion: motion, serviceWorkers: 'block' });
    const page = await context.newPage(); const errors = [], blocked = [];
    await context.route('**/*', route => { const url = route.request().url(); if (url.startsWith('data:') || url === 'about:blank') return route.continue(); blocked.push(url); return route.abort(); });
    page.on('pageerror', error => errors.push(error.message));
    await page.clock.install({ time: new Date('2026-01-01T00:00:00Z') });
    await page.setContent(fixture, { waitUntil: 'domcontentloaded' });
    await textEquals(page.locator('#health'), 'Available', 'initial health');
    await page.waitForFunction(()=>!!window.__COLDWATCH_SPATIAL__&&document.body.classList.contains('cw-spatial-enabled'),null,{timeout:10000});
    if(!(await page.locator('#cw-value').isVisible()))throw new Error('Spatial primary must be visible');
    await page.locator('#cw-2d').click();
    if(!(await page.locator('#value').isVisible()))throw new Error('Independent monitor must remain available');
    if (theme === 'dark') await page.locator('#theme').click();
    if (await page.locator('html').getAttribute('data-theme') !== theme) throw new Error(`theme did not switch to ${theme}`);
    await page.locator('#cw-launch-spatial').click();
    await page.waitForFunction(()=>!document.body.classList.contains('cw-2d-mode'));
    for (const [state, [health, value, tone]] of Object.entries(expected)) {
      const before = await page.evaluate(() => window.__cwSmoke.requests);
      await page.evaluate(state => { window.__cwSmoke.state = state; }, state);
      await page.locator('#cw-refresh').click();
      await page.waitForFunction(n => window.__cwSmoke.requests > n, before);
      if (await page.locator('#refresh').isDisabled()) throw new Error('refresh remained disabled');
      await textEquals(page.locator('#health'), health, `${state} health`);
      await textEquals(page.locator('#value'), value, `${state} value`);
      await textEquals(page.locator('#cw-value'),value,`${state} spatial value`);
      await textEquals(page.locator('#cw-reading-state'),health,`${state} spatial health`);
      if (await page.locator('#hero').getAttribute('data-tone') !== tone) throw new Error(`${state} tone mismatch`);
      if (!(await page.locator('#cameraImage').isHidden())) throw new Error(`${state} camera image should be hidden`);
      if (!(await page.locator('#cameraOverlay').isHidden())) throw new Error(`${state} camera overlay should be hidden`);
      if (!(await page.locator('#zoomCamera').isDisabled())) throw new Error(`${state} zoom should be disabled without a snapshot`);
      const overflow = await page.evaluate(() => document.documentElement.scrollWidth > innerWidth);
      if (overflow) throw new Error(`horizontal overflow at ${width}px / ${theme} / ${motion} / ${state}`);
      if (errors.length || blocked.length) throw new Error(`browser errors or requests at ${width}px / ${theme} / ${motion} / ${state}: ${errors.join('|')} ${blocked.join('|')}`);
      casesPassed++;
    }
    await page.locator('#cw-2d').click();
    if(!(await page.locator('#value').isVisible()))throw new Error('2D fallback lost');
    await context.close();
  }
  console.log(JSON.stringify({ casesPassed, viewports: [360, 768, 1024, 1440], themes: ['light', 'dark'], motionPreferences: ['no-preference', 'reduce'], data: 'synthetic fixture only', runtimeRequests: 0, pageErrors: allErrors }, null, 2));
} finally { await browser.close(); }
