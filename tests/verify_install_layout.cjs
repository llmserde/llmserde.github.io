// Run after build.py. An optional URL exercises the live deployment.
const assert = require('node:assert/strict');
const { readFileSync } = require('node:fs');
const { resolve } = require('node:path');
const { pathToFileURL } = require('node:url');
const { chromium } = require('playwright');

async function verify(page, label) {
  for (const width of [1440, 1280, 1024, 901, 900, 720, 390, 320]) {
    await page.setViewportSize({ width, height: 900 });
    const [title, toc, body] = await page.evaluate(() =>
      ['main h1', 'nav.toc', '.doc-body'].map(selector => {
        const { left, right, top, bottom, width } = document.querySelector(selector).getBoundingClientRect();
        return { left, right, top, bottom, width };
      })
    );
    const message = JSON.stringify({ label, width, title, toc, body });
    if (width > 900) {
      assert.ok(toc.right <= body.left && body.width > 2 * toc.width, message);
      if (label === 'current') assert.equal(title.left, body.left, message);
    } else {
      assert.ok(title.bottom <= toc.top && toc.bottom <= body.top, message);
      assert.equal(toc.left, body.left, message);
    }
    assert.ok(body.right <= width, message);
    console.log(label, width, 'sidebar', toc.left, toc.width, 'instructions', body.left, body.width);
  }
}

async function main() {
  const url = process.argv[2] || pathToFileURL(resolve(__dirname, '../_build/install.html')).href;
  const browser = await chromium.launch({ executablePath: process.env.CHROMIUM });
  try {
    const page = await browser.newPage();
    await page.goto(url);
    await verify(page, 'current');
    // Simulate an existing reader whose browser only has the shared document
    // styles from before the installation-specific layout was added.
    const css = readFileSync(resolve(__dirname, '../source/style.css'), 'utf8');
    const shared = css.split('/* END OPENRADIS SHARED DESIGN */')[0];
    assert.ok(shared.length < css.length);
    await page.evaluate(text => {
      const style = document.createElement('style');
      style.textContent = text;
      document.querySelector('link[rel="stylesheet"]').replaceWith(style);
    }, shared);
    await verify(page, 'shared');
  } finally {
    await browser.close();
  }
}

main().catch(error => { console.error(error); process.exitCode = 1; });
