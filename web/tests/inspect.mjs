import { chromium } from 'playwright';
import axe from 'axe-core';
import fs from 'node:fs/promises';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '../..');
const out = path.join(root, 'artifacts/phase09/browser-inspection-v1');
await fs.mkdir(out, { recursive: false });
const browser = await chromium.launch({ executablePath: process.env.CHROME_PATH || '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome', headless: true, args: ['--disable-background-networking', '--no-first-run'] });
const context = await browser.newContext({ viewport: { width: 1440, height: 1050 }, deviceScaleFactor: 1 });
const page = await context.newPage(); const errors = [], requests = [], results = [];
page.on('pageerror', e => errors.push(e.message));
page.on('console', m => { if (m.type() === 'error') errors.push(m.text()); });
page.on('request', r => requests.push(r.url()));
try {
  for (const route of ['overview', 'survey', 'benchmark', 'calibration', 'shift', 'population', 'reproducibility']) {
    await page.goto(`http://127.0.0.1:4173/#/${route}`);
    await page.getByRole('heading', { level: 1 }).waitFor(); await page.waitForLoadState('networkidle');
    await page.addScriptTag({ content: axe.source });
    const audit = await page.evaluate(async () => await window.axe.run(document, { runOnly: { type: 'tag', values: ['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa', 'best-practice'] } }));
    const overflow = await page.evaluate(() => document.documentElement.scrollWidth > innerWidth + 1);
    results.push({ route, title: await page.title(), overflow, violations: audit.violations.map(v => ({ id: v.id, impact: v.impact, description: v.description, nodes: v.nodes.map(n => ({ target: n.target, summary: n.failureSummary })) })) });
    await page.screenshot({ path: path.join(out, `${route}-desktop.png`), fullPage: route === 'overview' });
  }
  await page.setViewportSize({ width: 390, height: 844 });
  await page.goto('http://127.0.0.1:4173/#/overview'); await page.getByRole('heading', { level: 1 }).waitFor(); await page.waitForLoadState('networkidle');
  await page.screenshot({ path: path.join(out, 'overview-mobile.png'), fullPage: true });
  results.push({ route: 'overview-mobile', overflow: await page.evaluate(() => document.documentElement.scrollWidth > innerWidth + 1) });
  console.log(JSON.stringify({ browser: browser.version(), results, errors, externalRequests: requests.filter(u => !u.startsWith('http://127.0.0.1:4173/')) }));
} finally {
  await fs.writeFile(path.join(out, 'inspection.json'), JSON.stringify({ results, errors, requests }, null, 2));
  await browser.close();
}
