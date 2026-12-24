// Run after build.py. Pass https://llmserde.org/ to check the published site.
const assert = require('node:assert/strict');
const { createHash } = require('node:crypto');
const { readFile } = require('node:fs/promises');
const { resolve, sep } = require('node:path');
const { chromium } = require('playwright');

// Use a secure origin for local fetch() and clipboard behavior without a server.
async function openHome(page, url, blockWasm = false) {
  if (!url) {
    const root = resolve(__dirname, '../_build');
    const origin = 'https://llmserde.test';
    await page.route('**/*', async route => {
      const target = new URL(route.request().url());
      const path = resolve(root, '.' + decodeURIComponent(target.pathname));
      if (target.origin !== origin || !path.startsWith(root + sep)) return route.abort();
      await route.fulfill({ path, contentType: path.endsWith('.wasm') ? 'application/wasm' : undefined });
    });
    url = origin + '/index.html';
  }
  if (blockWasm) await page.route(/\/parser\.wasm(?:\?|$)/, route => route.abort());
  return page.goto(url);
}

async function verifyLayout(page, javaScriptEnabled) {
  const commands = page.locator('.quick-install pre code');
  const buttons = page.locator('.quick-install button');
  assert.equal(await commands.count(), 4);
  const installers = [/^cargo add .*llmserde-typed/, /^python -m pip install llmserde/,
    /^npm install .*llmserde/, /^sudo apt install llmserde-cli/];
  (await commands.allTextContents()).forEach((text, i) => assert.match(text, installers[i]));
  assert.equal(await buttons.count(), javaScriptEnabled ? 4 : 0);
  assert.equal(await page.locator('.demo-grid > div').count(), 3);
  assert.ok(await page.locator('#raw').isVisible());
  assert.equal(await page.locator('#raw').isEditable(), javaScriptEnabled);
  assert.equal(await page.locator('#save').isVisible(), javaScriptEnabled);
  assert.equal(await page.locator('#sample').isVisible(), javaScriptEnabled);
  assert.ok(await page.locator('.hero a[href="#where-llmserde-fits"]').isVisible());
  assert.ok(await page.locator('#full-json').isHidden());
  assert.deepEqual(await page.locator('a[href^="#"]').evaluateAll(links =>
    links.map(a => a.hash).filter(hash => !document.getElementById(hash.slice(1)))), []);

  for (const [width, height] of [[1440,940], [1280,720], [1024,768], [900,768], [601,820], [390,844], [320,640]]) {
    await page.setViewportSize({ width, height });
    assert.ok(await page.locator('.hero a[href="#where-llmserde-fits"]').isVisible());
    const layout = await page.evaluate(() => {
      const bottom = el => el.getBoundingClientRect().bottom + scrollY;
      return {
        overflow: document.documentElement.scrollWidth - innerWidth,
        exampleEnd: bottom(document.querySelector('.demo-grid')),
        clipped: Array.from(document.querySelectorAll('.quick-install pre, .demo-grid pre, #raw'))
          .some(el => el.scrollWidth > el.clientWidth || el.scrollHeight > el.clientHeight + 1),
        commands: Array.from(document.querySelectorAll('.quick-install pre'), bottom)
      };
    });
    const message = JSON.stringify({ width, height, javaScriptEnabled, layout });
    assert.equal(layout.overflow, 0, message);
    assert.equal(layout.clipped, false, message);
    if (width >= 1024) assert.ok(layout.exampleEnd <= height, message);
    const firstScreen = layout.commands.filter(end => end <= height).length;
    assert.ok(firstScreen >= (width >= 1024 ? 4 : 1), message);
    console.log(width, javaScriptEnabled, 'commands on first screen', firstScreen);
    if (javaScriptEnabled) {
      for (let i = 0; i < 4; ++i) {
        await buttons.nth(i).click({ timeout: 3000 });
        assert.equal(await page.evaluate(() => window.copied), await commands.nth(i).textContent());
      }
    }
  }

  assert.ok(await page.locator('[data-case="competing_actions"] .returned-value').isVisible());
  const envelope = page.locator('.raw-envelope');
  assert.ok(await envelope.isHidden());
  await page.locator('details:has(> .raw-envelope) > summary').click();
  assert.ok(await envelope.isVisible());
  await page.locator('#full summary').click();
  assert.ok(await page.locator('#full-json').isVisible());
  assert.equal(await page.locator('#export').isVisible(), javaScriptEnabled);
  await page.locator('#full summary').click();
}

async function download(page, selector) {
  const [file] = await Promise.all([page.waitForEvent('download'), page.locator(selector).click()]);
  return JSON.parse(await readFile(await file.path(), 'utf8'));
}

async function loadTest(page, test, outcome) {
  const [chooser] = await Promise.all([page.waitForEvent('filechooser'), page.locator('#load').click()]);
  await chooser.setFiles({
    name: 'case.json', mimeType: 'application/json', buffer: Buffer.from(JSON.stringify(test))
  });
  await page.locator('#outcome').filter({ hasText: outcome }).waitFor();
}

const result = async page => JSON.parse(await page.locator('#full-json').textContent());

async function verifyParser(page, review, batch, assets) {
  await page.setViewportSize({ width: 1280, height: 900 });
  const raw = page.locator('#raw');
  const menu = page.locator('#sample');
  const compare = page.locator('#compare');
  assert.equal(await menu.inputValue(), 'review');
  const savedReview = await download(page, '#save');
  assert.deepEqual(savedReview.expected, review);
  const example = await page.locator('#duplicate-keys pre code').textContent();
  assert.equal(example.trim().split('\n').length, 10);
  assert.ok(example.includes(await raw.inputValue()));
  await compare.click();
  assert.equal(await menu.inputValue(), 'finding');
  assert.deepEqual((await result(page)).value, {items: [{severity: 'high', line: 3}]});
  await compare.click();
  assert.deepEqual(await result(page), review);
  await menu.selectOption('emptyReview');
  assert.deepEqual((await result(page)).value, {items: []});
  await loadTest(page, savedReview, /^Match\./);
  assert.deepEqual(await result(page), review);
  await menu.selectOption('largeId');
  assert.equal((await result(page)).error.code, 'unsafe_integer');
  assert.match(await page.locator('#summary').textContent(), /9007199254740992/);

  await menu.selectOption('tags');
  const initial = await result(page);
  assert.deepEqual(initial, batch.result);
  assert.deepEqual(initial.value, {tags: ['rust', 'json']});
  assert.equal(initial.report.checks.original_syntax, 'failed');
  assert.deepEqual(initial.report.transformations.operations.map(op => op.code),
    ['extract_candidate', 'syntax_normalization']);
  const saved = await download(page, '#save');
  assert.equal(saved.raw, await raw.inputValue());
  assert.deepEqual(saved.expected, initial);
  assert.equal(saved.format, 'llmserde-demo/1');
  assert.equal(saved.parser, 'llmserde/0.1.0');
  assert.match(saved.wasm_sha256, /^[0-9a-f]{64}$/);

  // Changing only the syntax must flag a report mismatch even when both values agree.
  await compare.click();
  const clean = await result(page);
  assert.deepEqual(clean.value, initial.value);
  assert.equal(clean.report.checks.original_syntax, 'passed');
  assert.deepEqual(clean.report.transformations.operations.map(op => op.code), ['extract_candidate']);
  await loadTest(page, { ...saved, raw: await raw.inputValue() }, /Mismatch.*report\.checks\.original_syntax/i);
  await compare.click();
  assert.deepEqual(await result(page), initial);

  assert.equal(initial.report.outcome.was_extracted, false);
  await page.locator('#sample').selectOption('fenced');
  const fenced = await result(page);
  assert.deepEqual(fenced.value, initial.value);
  assert.equal(fenced.report.outcome.was_extracted, true);
  assert.deepEqual(fenced.report.transformations.operations.map(op => op.code), ['extract_candidate']);
  assert.match(await page.locator('#insight').textContent(), /code fence/);
  assert.ok(await compare.isHidden());
  await page.locator('#sample').selectOption('wrongType');
  const wrongType = await result(page);
  assert.equal(wrongType.status, 'accepted');
  assert.deepEqual(wrongType.value, { tags: 'rust' });
  assert.equal(wrongType.report.checks.application_type, 'not_run');
  assert.match(await page.locator('#insight').textContent(), /array of strings/);

  for (const [sample, code] of [['clean'], ['dupe', 'duplicate_key'], ['two', 'ambiguous_candidates'], ['truncated']]) {
    await page.locator('#sample').selectOption(sample);
    const current = await result(page);
    if (sample === 'dupe') assert.equal(current.report.checks.deserialization, 'not_run');
    if (sample === 'clean') {
      assert.deepEqual(current.value, initial.value);
      assert.deepEqual(current.report.transformations.operations, []);
    } else {
      assert.equal(current.status, 'rejected');
      assert.ok(!('value' in current));
      if (code) assert.equal(current.error.code, code);
      assert.equal(await page.locator('#value').textContent(), current.error.code);
    }
  }

  // An editable reply outside the sample set also checks byte-based selection.
  const prefix = 'Réponse: ';
  const object = '{"project":"café","count":42,}';
  await raw.fill(prefix + object);
  const parsed = await result(page);
  assert.deepEqual(parsed.value, { project: 'café', count: 42 });
  assert.deepEqual(JSON.parse(await page.locator('#value').textContent()), parsed.value);
  assert.deepEqual(parsed.report.selection.input_span, [Buffer.byteLength(prefix), Buffer.byteLength(prefix + object)]);
  await page.locator('#replay').click();
  await page.locator('#outcome').filter({ hasText: /Replay matched/i }).waitFor();
  await page.locator('#full summary').click();
  assert.deepEqual(await download(page, '#export'), parsed);
  const custom = await download(page, '#save');
  assert.deepEqual(custom.expected, parsed);
  await raw.fill('unrelated');
  await loadTest(page, custom, /^Match\./i);
  assert.deepEqual(await result(page), parsed);
  custom.expected.report.checks.schema = 'passed';
  await loadTest(page, custom, /Mismatch.*report\.checks\.schema/i);
  custom.options.repair_truncation = true;
  await loadTest(page, custom, /policy/i);
  // Reload the actual downloaded file. Re-encoding it could hide a size regression.
  await page.locator('#full summary').click();
  const nested = '['.repeat(49) + Array(23000).fill(1).join(',') + ']'.repeat(49);
  await raw.fill(nested);
  assert.equal((await result(page)).status, 'accepted');
  const [file] = await Promise.all([page.waitForEvent('download'), page.locator('#save').click()]);
  await raw.fill('unrelated');
  await page.locator('#file').setInputFiles(await file.path());
  await page.locator('#outcome').filter({ hasText: /^Match\./i }).waitFor();
  assert.equal(await raw.inputValue(), nested);

  await raw.fill('é'.repeat(32769)); // 65,538 bytes
  assert.ok(await page.locator('#save').isDisabled());
  assert.equal(await page.locator('#full-json').textContent(), '');

  await page.locator('#sample').selectOption('tags');
  await page.locator('#suite').click();
  await page.locator('#check-summary').filter({ hasText: /18\s*\/\s*18/ }).waitFor();
  const rows = page.locator('#results li');
  assert.equal(await rows.count(), 18);
  assert.equal(new Set(await rows.allTextContents()).size, 18);
  assert.equal(await page.locator('#results .refusal').count(), 0);
  // The downloaded regression test must identify the same binary as the running page.
  const script = page.locator('script[data-wasm][data-cases]');
  for (const [file, attribute] of [['parser.wasm', 'data-wasm'], ['demo-data.json', 'data-cases']]) {
    const response = assets.get(file);
    assert.ok(response?.ok(), `Missing demo asset ${file}`);
    const digest = createHash('sha256').update(await response.body()).digest('hex');
    assert.equal(digest, await script.getAttribute(attribute));
    if (file === 'parser.wasm') assert.equal(digest, saved.wasm_sha256);
  }
  await page.setViewportSize({ width: 320, height: 640 });
  assert.equal(await page.evaluate(() => document.documentElement.scrollWidth - innerWidth), 0);
}

async function main() {
  const browser = await chromium.launch({ executablePath: process.env.CHROMIUM });
  try {
    let recorded;
    for (const javaScriptEnabled of [false, true]) {
      const page = await browser.newPage({ javaScriptEnabled, acceptDownloads: true });
      const errors = [];
      const assets = new Map();
      page.on('pageerror', error => errors.push(error.message));
      page.on('response', response => {
        const name = new URL(response.url()).pathname.split('/').pop();
        if (name === 'parser.wasm' || name === 'demo-data.json') assets.set(name, response);
      });
      // Exercise the real click handler without writing to the system clipboard.
      await page.addInitScript(() => Object.defineProperty(navigator, 'clipboard', {
        value: { writeText: async value => { window.copied = value; } }
      }));
      await openHome(page, process.argv[2]);
      if (javaScriptEnabled) await page.locator('#raw:not([readonly])').waitFor();
      await page.waitForLoadState('networkidle'); // Chromium can request the favicon after load.
      // Editing, replay, file I/O and conformance must all stay local once ready.
      const requests = [];
      page.on('request', request => {
        if (/^https?:/.test(request.url())) requests.push(request.url());
      });
      page.on('websocket', socket => requests.push(socket.url()));
      const [input, batch] = (await page.locator('code.language-json').allTextContents()).map(text => JSON.parse(text));
      assert.equal(input.id, 'r42');
      assert.equal(batch.id, input.id);
      assert.equal(input.text, 'Suggested tags:\n{"tags":["rust","json"],}');
      assert.deepEqual(JSON.parse(await page.locator('#raw').inputValue()), {items: []});
      const initial = await result(page);
      assert.equal(initial.status, 'rejected');
      assert.equal(initial.error.code, 'duplicate_key');
      assert.equal(initial.report.checks.original_syntax, 'passed');
      assert.equal(initial.report.checks.deserialization, 'not_run');
      assert.equal(await page.locator('#value').textContent(), initial.error.code);
      assert.match(await page.locator('#ruling').textContent(), /rejected/i);
      await verifyLayout(page, javaScriptEnabled);
      if (javaScriptEnabled) {
        assert.deepEqual(initial, recorded);
        await verifyParser(page, initial, batch, assets);
      } else {
        recorded = initial;
        assert.equal(assets.size, 0);
      }
      assert.deepEqual(errors, []);
      assert.deepEqual(requests, []);
      await page.close();
    }
    const fallback = await browser.newPage();
    await openHome(fallback, process.argv[2], true);
    await fallback.locator('#demo-notice').filter({ hasText: /recorded result/i }).waitFor();
    assert.equal(await fallback.locator('#raw').isEditable(), false);
    assert.ok(await fallback.locator('#save').isHidden());
    assert.ok(await fallback.locator('#sample').isHidden());
    await fallback.locator('#full summary').click();
    assert.ok(await fallback.locator('#full-json').isVisible());
    assert.deepEqual(await result(fallback), recorded);
    console.log('PASS install commands, static and failed-WASM fallback, local replay, downloads and 18 reference cases');
  } finally {
    await browser.close();
  }
}
main().catch(error => { console.error(error); process.exitCode = 1; });
