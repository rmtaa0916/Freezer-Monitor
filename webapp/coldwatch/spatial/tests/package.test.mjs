import test from 'node:test';
import assert from 'node:assert/strict';
import { readFile } from 'node:fs/promises';
import { resolve } from 'node:path';
import { fileURLToPath } from 'node:url';

const root = resolve(fileURLToPath(new URL('..', import.meta.url)));

test('canonical Apps Script Index is the production spatial artifact', async () => {
  const [canonical, packaged, legacy] = await Promise.all([
    readFile(resolve(root, '../Index.html'), 'utf8'),
    readFile(resolve(root, 'dist/apps-script/Index.html'), 'utf8'),
    readFile(resolve(root, 'base/Index.html'), 'utf8'),
  ]);

  assert.equal(canonical, packaged, 'Apps Script entry point must match the reviewed production bundle');
  assert.match(canonical, /id="cw-spatial"/);
  assert.match(canonical, /getFreezerDashboard/);
  assert.doesNotMatch(canonical, /__COLDWATCH_DEMO__=true/);
  assert.doesNotMatch(legacy, /id="cw-spatial"/);
  assert.match(legacy, /getFreezerDashboard/);
});
