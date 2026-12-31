import { chromium } from 'playwright';
import axe from 'axe-core';
import assert from 'node:assert/strict';
import fs from 'node:fs/promises';
import path from 'node:path';
import crypto from 'node:crypto';
import { fileURLToPath } from 'node:url';

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '../..');
const base = process.env.TEST_BASE_URL || 'http://127.0.0.1:4173';
const out = path.join(root, 'artifacts/phase09', process.env.RUN_ID || 'browser-acceptance-v1');
await fs.mkdir(out, { recursive: false });
const dataRoot = path.join(root, 'web/public/research/phase09-v2');
const manifest = JSON.parse(await fs.readFile(path.join(dataRoot, 'manifest.json'), 'utf8'));
const browser = await chromium.launch({ executablePath: process.env.CHROME_PATH || '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome', headless: true, args: ['--disable-background-networking', '--no-first-run'] });
const routes = ['overview', 'survey', 'benchmark', 'calibration', 'shift', 'population', 'reproducibility'];
const results = { status: 'running', browser: browser.version(), axe: axe.version, pages: [], steps: [], consoleErrors: [], externalRequests: [], initialJsonBytes: 0 };
const contexts = [];
async function context(options = {}) {
  const ctx = await browser.newContext({ viewport: { width: 1440, height: 1000 }, deviceScaleFactor: 1, ...options }); contexts.push(ctx); return ctx;
}
function track(page, expectedErrors = false) {
  page.on('request', r => { if (!r.url().startsWith(base + '/')) results.externalRequests.push(r.url()); });
  page.on('pageerror', e => { if (!expectedErrors) results.consoleErrors.push(e.message); });
  page.on('console', m => { if (!expectedErrors && m.type() === 'error') results.consoleErrors.push(m.text()); });
}
async function ready(page, route) {
  await page.goto(`${base}/#/${route}`); await page.locator(`h1[data-page-number="${String(routes.indexOf(route.split('?')[0]) + 1).padStart(2, '0')}"]`).waitFor(); await page.waitForLoadState('networkidle');
}
async function audit(page, route, mode) {
  await page.addScriptTag({ content: axe.source });
  const check = await page.evaluate(async () => await window.axe.run(document, { runOnly: { type: 'tag', values: ['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa', 'best-practice'] } }));
  const overflow = await page.evaluate(() => document.documentElement.scrollWidth > innerWidth + 1);
  const rec = { route, mode, overflow, violations: check.violations.map(v => ({ id: v.id, impact: v.impact, nodes: v.nodes.map(n => ({ target: n.target, summary: n.failureSummary })) })) };
  results.pages.push(rec); assert.equal(overflow, false, `${mode}/${route}: body overflow`);
  assert.deepEqual(rec.violations, [], `${mode}/${route}: accessibility findings`);
}
async function step(name, fn) { await fn(); results.steps.push({ name, status: 'passed' }); }
function value(v) { return typeof v === 'number' ? v : v?.status === 'finite' ? v.value : null; }
try {
  for (const mode of ['desktop-light', 'desktop-dark', 'mobile-light', 'mobile-dark']) {
    const ctx = await context({ viewport: mode.startsWith('mobile') ? { width: 390, height: 844 } : { width: 1440, height: 1000 } });
    await ctx.addInitScript(theme => localStorage.setItem('redshiftlab-theme', theme), mode.endsWith('dark') ? 'dark' : 'light');
    const page = await ctx.newPage(); track(page);
    for (const route of routes) {
      await ready(page, route); await audit(page, route, mode);
      if (mode === 'desktop-light' || route === 'overview') await page.screenshot({ path: path.join(out, `${route}-${mode}.png`), fullPage: route === 'overview' });
    }
    await ctx.close();
  }
  const ctx = await context(); const page = await ctx.newPage(); track(page);
  await step('exact metric values across features, cohorts and fit realizations', async () => {
    for (const [feature, cohort, seed] of [['F1', 'all', 'mean'], ['F0', 'all', 'mean'], ['F1', 'photsys:N', 'mean'], ['F1', 'all', '17'], ['F0', 'all', '43'], ['F1', 'missing_wise:True', '101']]) {
      await ready(page, `benchmark?${new URLSearchParams({ feature, cohort, seed })}`);
      await page.getByLabel('Metric', { exact: true }).selectOption('crps');
      const source = JSON.parse(await fs.readFile(path.join(dataRoot, `benchmark/${feature}/${cohort.replaceAll(':', '_')}.json`), 'utf8')).data;
      const rows = seed === 'mean' ? source.aggregate : source.per_seed.filter(r => String(r.descriptor.seed) === seed);
      const actual = await page.getByTestId('metric-value').evaluateAll(nodes => nodes.map(n => ({ family: n.dataset.family, value: n.dataset.value })));
      assert.equal(actual.length, rows.length);
      for (const r of rows) {
        const f = r.family || `${r.descriptor.feature_set}/${r.descriptor.condition}/${r.descriptor.method}/${r.descriptor.calibration_variant}`;
        const cell = actual.find(c => c.family === f); const n = value(r.metrics?.crps);
        assert.equal(cell.value === '' ? null : Number(cell.value), n);
      }
      await page.getByLabel('Exact values', { exact: true }).check();
      const p1 = rows.find(r => (r.family || r.descriptor.method).includes('P1') && value(r.metrics?.crps) !== null);
      const f = p1.family || `${p1.descriptor.feature_set}/${p1.descriptor.condition}/${p1.descriptor.method}/${p1.descriptor.calibration_variant}`;
      assert.equal((await page.locator(`[data-testid="metric-value"][data-family="${f}"]`).innerText()).trim(), String(value(p1.metrics.crps)));
    }
  });
  await step('infinite NLL and point-only score applicability', async () => {
    await ready(page, 'benchmark'); await page.getByLabel('Metric', { exact: true }).selectOption('common_density_nll');
    const b1 = page.locator('[data-testid="metric-value"][data-family="F1/random_control/B1/uncalibrated"]');
    assert.equal(await b1.getAttribute('data-status'), 'positive_infinity'); assert.equal(await b1.getAttribute('data-value'), ''); assert.match(await b1.innerText(), /∞/);
    await page.getByLabel('Metric', { exact: true }).selectOption('crps');
    const b0 = page.locator('[data-testid="metric-value"][data-family="F1/random_control/B0/uncalibrated"]');
    assert.equal(await b0.getAttribute('data-status'), 'not_applicable'); assert.match(await b0.innerText(), /Not supplied/);
  });
  await step('empty predeclared cohorts never display fabricated metrics', async () => {
    for (const route of ['benchmark', 'calibration', 'population']) {
      await ready(page, route); await page.getByLabel('Frozen cohort', { exact: true }).selectOption('magnitude_group:invalid_r');
      await page.getByRole('heading', { name: 'Empty frozen cohort' }).first().waitFor(); await page.waitForLoadState('networkidle');
      assert.equal(await page.locator('[data-testid="metric-value"][data-value]:not([data-value=""])').count(), 0);
      assert.equal(await page.locator('main svg').count(), 0);
    }
  });
  await step('exact saved population masses and geometric curves', async () => {
    await ready(page, 'population'); const source = JSON.parse(await fs.readFile(path.join(dataRoot, 'population/F1/all.json'), 'utf8')).data;
    for (const method of ['random_control/P1', 'moderate/P1_selected']) {
      await page.getByLabel('Saved method / source', { exact: true }).selectOption(method);
      const curve = source.curves.find(c => c.family === `F1/${method}/density_stack`);
      const massSummary = page.locator('summary').filter({ hasText: 'Inspect exact normalized population masses' });
      if (!(await massSummary.evaluate(el => el.parentElement.open))) await massSummary.click();
      for (const i of [0, 75, 149]) assert.equal(Number(await page.locator(`[data-testid="population-mass"][data-index="${i}"]`).getAttribute('data-value')), curve.mean_mass[i]);
      const gSummary = page.locator('summary').filter({ hasText: 'Inspect exact primary curve values' });
      if (!(await gSummary.evaluate(el => el.parentElement.open))) await gSummary.click();
      for (const i of [0, 37, 75]) assert.equal(Number(await page.locator(`[data-testid="geometry-value"][data-index="${i}"]`).getAttribute('data-value')), curve.mean_prediction_g[i]);
    }
  });
  await step('keyboard navigation, skip link, theme persistence and mobile widths', async () => {
    await page.setViewportSize({ width: 390, height: 844 }); await ready(page, 'overview');
    await page.locator('.skip-link').focus(); await page.keyboard.press('Enter');
    assert.equal(await page.evaluate(() => document.activeElement.id), 'main'); assert.match(page.url(), /overview/);
    await page.getByRole('button', { name: 'Explore sections' }).focus(); await page.keyboard.press('Enter');
    await page.locator('nav').getByRole('link', { name: /Shift explorer/ }).focus(); await page.keyboard.press('Enter');
    await page.locator('h1[data-page-number="05"]').waitFor(); await page.waitForFunction(() => document.activeElement.matches('h1[data-page-number="05"]')); await page.waitForLoadState('networkidle');
    assert.equal(await page.getByRole('button', { name: 'Explore sections' }).getAttribute('aria-expanded'), 'false');
    assert.equal(await page.evaluate(() => document.activeElement.tagName), 'H1');
    await page.getByRole('button', { name: /Light appearance: switch to dark/ }).click(); await page.reload(); await page.getByRole('heading', { level: 1 }).waitFor();
    assert.equal(await page.evaluate(() => document.documentElement.dataset.theme), 'dark');
    for (const width of [320, 375, 768]) { await page.setViewportSize({ width, height: 900 }); await ready(page, 'overview'); assert.equal(await page.evaluate(() => document.documentElement.scrollWidth > innerWidth + 1), false); }
    await ready(page, 'benchmark'); const select = page.getByLabel('Photometric features', { exact: true }); await select.focus(); await page.keyboard.press('f');
    await page.waitForFunction(() => document.querySelector('select').value === 'F0'); await page.waitForLoadState('networkidle'); assert.match(page.url(), /feature=F0/);
  });
  await step('initial JSON payload is bounded and only overview files are fetched', async () => {
    const fresh = await context(); const p = await fresh.newPage(); const records = []; track(p);
    p.on('response', r => { if (r.url().endsWith('.json')) records.push(r.url()); }); await ready(p, 'overview');
    const names = [...new Set(records.map(u => u.split('/phase09-v2/')[1]))]; assert.deepEqual(names.sort(), ['manifest.json', 'overview.json']);
    results.initialJsonBytes = (await fs.stat(path.join(dataRoot, 'manifest.json'))).size + (await fs.stat(path.join(dataRoot, 'overview.json'))).size;
    assert.ok(results.initialJsonBytes < 500000); await fresh.close();
  });
  await step('loading, missing-export recovery and checksum failure states', async () => {
    const fresh = await context(); const p = await fresh.newPage(); track(p, true); let fail = true;
    await p.route('**/research/phase09-v2/manifest.json', async route => { if (fail) await route.fulfill({ status: 404, body: 'missing export' }); else { await new Promise(r => setTimeout(r, 800)); await route.continue(); } });
    await p.goto(base); await p.getByRole('heading', { name: 'View unavailable' }).waitFor(); fail = false; await p.getByRole('button', { name: 'Retry this view' }).click(); await p.getByText('Loading verified frozen aggregates…', { exact: true }).waitFor();
    await p.getByRole('heading', { level: 1 }).waitFor(); await p.waitForLoadState('networkidle');
    await p.route('**/research/phase09-v2/benchmark/F1/all.json', route => route.fulfill({ status: 200, contentType: 'application/json', body: '{"tampered":true}' }));
    await p.goto(base + '/#/benchmark'); await p.getByRole('heading', { name: 'View unavailable' }).waitFor(); assert.match(await p.locator('main').innerText(), /integrity check failed/); assert.equal(await p.getByTestId('metric-value').count(), 0); await fresh.close();
  });
  await step('mixed evidence is withheld; synthetic mode is labeled on every page', async () => {
    const mutated = structuredClone(manifest); mutated.evidence_kind = 'synthetic_fixture'; const packets = new Map();
    for (const [name] of Object.entries(manifest.files)) {
      if (!name.endsWith('.json') || name.startsWith('downloads/')) continue;
      const packet = JSON.parse(await fs.readFile(path.join(dataRoot, name), 'utf8')); packet.evidence_kind = 'synthetic_fixture'; const bytes = Buffer.from(JSON.stringify(packet)); packets.set(name, bytes);
      mutated.files[name] = { bytes: bytes.length, sha256: crypto.createHash('sha256').update(bytes).digest('hex') };
    }
    const fresh = await context(); const p = await fresh.newPage(); track(p);
    await p.route('**/research/phase09-v2/**', async route => { const name = new URL(route.request().url()).pathname.split('/phase09-v2/')[1]; if (name === 'manifest.json') return route.fulfill({ contentType: 'application/json', body: JSON.stringify(mutated) }); if (packets.has(name)) return route.fulfill({ contentType: 'application/json', body: packets.get(name) }); return route.continue(); });
    for (const route of routes) { await ready(p, route); assert.ok(await p.locator('.evidence-banner.synthetic').isVisible()); assert.match(await p.title(), /^Synthetic engineering fixture/); }
    assert.ok(await p.locator('a[download][aria-disabled="true"]').count() > 0); await fresh.close();
    const mixed = structuredClone(manifest); const body = packets.get('overview.json'); mixed.files['overview.json'] = { bytes: body.length, sha256: crypto.createHash('sha256').update(body).digest('hex') };
    const bad = await context(); const q = await bad.newPage(); track(q, true); await q.route('**/manifest.json', r => r.fulfill({ contentType: 'application/json', body: JSON.stringify(mixed) })); await q.route('**/overview.json', r => r.fulfill({ contentType: 'application/json', body })); await q.goto(base); await q.getByRole('heading', { name: 'View unavailable' }).waitFor(); assert.match(await q.locator('main').innerText(), /Mixed evidence/); await bad.close();
  });
  assert.deepEqual(results.consoleErrors, []); assert.deepEqual(results.externalRequests, []);
  results.status = 'passed'; console.log(JSON.stringify({ status: results.status, browser: results.browser, page_audits: results.pages.length, interaction_checks: results.steps.length, initial_json_bytes: results.initialJsonBytes, console_errors: results.consoleErrors.length, external_requests: results.externalRequests.length }));
} catch (e) {
  results.status = 'failed'; results.failure = { message: e.message, stack: e.stack }; console.error(e); process.exitCode = 1;
} finally {
  await fs.writeFile(path.join(out, 'results.json'), JSON.stringify(results, null, 2));
  for (const ctx of contexts) await ctx.close().catch(() => {}); await browser.close();
}
