// Local-only acceptance. Reads the finished build; never starts candidates or solvers.
import fs from 'node:fs';
import path from 'node:path';
import crypto from 'node:crypto';
import assert from 'node:assert/strict';
import { chromium } from '@playwright/test';
import { turnStatus, caseStatus, candidateCause } from '../src/human150-grade.mjs';
const args = {};
for (let i = 2; i < process.argv.length; i += 2) {
  const k = { '--dist': 'dist', '--url': 'url', '--output': 'output' }[process.argv[i]];
  assert(k && process.argv[i + 1]);
  args[k] = process.argv[i + 1];
}
assert(args.dist && args.url && args.output);
const base = new URL(args.url);
assert(['127.0.0.1', 'localhost', '[::1]'].includes(base.hostname), 'Local acceptance only');
const read = (p) => JSON.parse(fs.readFileSync(p)),
  sha = (b) => crypto.createHash('sha256').update(b).digest('hex');
const catalogue = read(path.join(args.dist, 'catalogue.json')),
  audit = read(path.join(args.dist, 'export-audit.json'));
assert.equal(catalogue.cases.length, 150);
for (const a of audit.assets)
  assert.equal(sha(fs.readFileSync(path.join(args.dist, a.url))), a.sha256, a.url);
for (const a of audit.copies) assert.equal(sha(fs.readFileSync(a.source)), a.sha256, a.source);
const browser = await chromium.launch({ headless: true, args: ['--enable-unsafe-swiftshader'] });
const context = await browser.newContext({
  viewport: { width: 1520, height: 1000 },
  acceptDownloads: true,
});
const page = await context.newPage(),
  errors = [],
  consoleErrors = [],
  httpErrors = [],
  opened = [];
page.on('pageerror', (e) => errors.push(e.message));
page.on('console', (m) => {
  if (m.type() === 'error') consoleErrors.push(m.text());
});
page.on('response', (r) => {
  if (r.status() >= 400) httpErrors.push({ url: r.url(), status: r.status() });
});
try {
  await page.goto(new URL('v3/index.html', base).href);
  for (const c of catalogue.cases)
    for (const t of c.turns) {
      await page.evaluate(
        ({ id, turn }) => {
          location.hash = id + '?turn=' + turn;
        },
        { id: c.id, turn: t.id },
      );
      await page.waitForFunction(
        ({ id, turn }) => {
          const p = document.querySelector('#detail');
          return p?.dataset.case === id && p?.dataset.turn === turn && p?.dataset.ready === 'true';
        },
        { id: c.id, turn: t.id },
        { timeout: 60000 },
      );
      await page
        .locator('.reference-host .scene-canvas canvas')
        .first()
        .waitFor({ state: 'attached' });
      await page.locator('.reference-host .scene-canvas canvas').first().scrollIntoViewIfNeeded();
      assert(
        await page
          .locator('.reference-host .scene-canvas canvas')
          .first()
          .evaluate((e) => e.width > 0 && e.height > 0),
      );
      const images = await page.locator('img[data-material]').evaluateAll(async (imgs) => {
        await Promise.all(imgs.map((i) => i.decode()));
        return imgs.every((i) => i.naturalWidth > 0);
      });
      assert(images, c.id + '/' + t.id);
      assert.equal(await page.locator('.answer').count(), 2);
      for (const m of ['sol', 'luna']) {
        const title = await page.locator(`.answer[data-model="${m}"] h3`).first().textContent();
        assert.equal(
          title,
          m + ' · ' + { pass: '通过', fail: '未通过', pending: '待审' }[turnStatus(t[m].grade)],
        );
        for (const warning of t[m].modelExportWarnings || [])
          assert((await page.locator(`.answer[data-model="${m}"]`).textContent()).includes(warning));
        if (t[m].scopeNotice)
          assert(
            (await page.locator(`.answer[data-model="${m}"]`).textContent()).includes(
              t[m].scopeNotice.requiredDisplayNotice,
            ),
          );
      }
      // Every stored reference model/scene, including upper and combined L4 models.
      const select = page.locator('.reference-host select[aria-label="模型"]');
      if (await select.count()) {
        for (let i = 0; i < (await select.locator('option').count()); i++) {
          await select.selectOption(String(i));
          await page.locator('.reference-host canvas').first().waitFor({ state: 'attached' });
        }
      }
      opened.push({ caseId: c.id, turnId: t.id });
      if (opened.length % 20 === 0) console.log(JSON.stringify({ openedTurns: opened.length }));
    }
  // Decode all original drawings through Chromium, including attachments not selected initially.
  const png = audit.assets.filter((a) => /\.png$/i.test(a.url));
  const drawingErrors = await page.evaluate(
    async (urls) => {
      const failed = [];
      for (let i = 0; i < urls.length; i += 8) {
        await Promise.all(
          urls.slice(i, i + 8).map(async (url) => {
            const im = new Image();
            im.src = url;
            try {
              await im.decode();
              if (!im.naturalWidth) failed.push(url);
            } catch {
              failed.push(url);
            }
          }),
        );
      }
      return failed;
    },
    png.map((a) => new URL(a.url, base).href),
  );
  assert.deepEqual(drawingErrors, []);
  const expected = (key, value) =>
    catalogue.cases.filter((c) =>
      key === 'sol' || key === 'luna'
        ? caseStatus(c.turns, key) === value
        : key === 'primaryCause'
          ? c.turns.some((t) => ['sol', 'luna'].some((m) => candidateCause(t[m]) === value))
          : c[key] === value,
    ).length;
  for (const key of ['family', 'level', 'language', 'originGroup', 'sol', 'luna', 'primaryCause']) {
    const filter = page.locator('#' + key),
      values = await filter
        .locator('option')
        .evaluateAll((xs) => xs.map((x) => x.value).filter(Boolean));
    for (const value of values) {
      await filter.selectOption(value);
      assert.equal(await page.locator('#cases .case').count(), expected(key, value));
    }
    await filter.selectOption('');
  }
  await page.locator('#cases .case').first().click();
  await page.waitForFunction(() => document.querySelector('#detail')?.dataset.ready === 'true');
  const first = catalogue.cases[0].id;
  await page.locator('#review-note').fill('QA local-only note');
  await page.reload();
  await page.waitForFunction(() => document.querySelector('#detail')?.dataset.ready === 'true');
  assert.equal(await page.locator('#review-note').inputValue(), 'QA local-only note');
  const dl = page.waitForEvent('download');
  await page.locator('#export-notes').click();
  const downloaded = await dl;
  const notes = read(await downloaded.path());
  assert.equal(notes.notes[first].text, 'QA local-only note');
  await page.locator('#review-note').fill('');
  await page.getByRole('button', { name: '下一题 →', exact: true }).click();
  assert.equal(await page.locator('#detail').getAttribute('data-case'), catalogue.cases[1].id);
  await page.getByRole('button', { name: '← 上一题', exact: true }).click();
  assert.equal(await page.locator('#detail').getAttribute('data-case'), first);
  await page.waitForFunction(() => document.querySelector('#detail')?.dataset.ready === 'true');
  await page.getByRole('button', { name: '放大图纸', exact: true }).click();
  assert(await page.locator('dialog').isVisible());
  await page.getByRole('button', { name: '放大', exact: true }).click();
  assert.equal(await page.locator('dialog img').evaluate((i) => i.style.width), '150%');
  await page.getByRole('button', { name: '关闭', exact: true }).click();
  await page.getByRole('button', { name: 'luna 的投递原件', exact: true }).click();
  await page.locator('img[data-material]').evaluate((i) => i.decode());
  await page.setViewportSize({ width: 390, height: 844 });
  await page.waitForTimeout(200);
  assert(
    await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth),
    'Mobile overflow',
  );
  assert.deepEqual(errors, []);
  assert.deepEqual(consoleErrors, []);
  assert.deepEqual(httpErrors, []);
  const report = {
    at: new Date().toISOString(),
    casesOpened: new Set(opened.map((x) => x.caseId)).size,
    turnsOpened: opened.length,
    opened,
    pageErrors: errors,
    consoleErrors,
    httpErrors,
    drawingsDecoded: png.length,
    allOriginalCopiesVerified: audit.copies.length,
    uniqueBuildAssetsVerified: audit.assets.length,
    filtersAndNavigationPassed: true,
    notesPersistenceAndExportPassed: true,
    zoomPassed: true,
    mobilePassed: true,
  };
  fs.writeFileSync(args.output, JSON.stringify(report, null, 2) + '\n', { flag: 'wx' });
  console.log(JSON.stringify({ ...report, opened: undefined }));
} catch (error) {
  const failure = {
    at: new Date().toISOString(),
    error: String(error),
    opened,
    errors,
    consoleErrors,
    httpErrors,
    url: page.url(),
  };
  fs.writeFileSync(args.output + '.failure.json', JSON.stringify(failure, null, 2) + '\n', {
    flag: 'wx',
  });
  await page.screenshot({ path: args.output + '.failure.png' }).catch(() => {});
  throw error;
} finally {
  await browser.close();
}
