// Run after build.py. Pass https://llmserde.org/ to check the published site.
const assert = require('node:assert/strict');
const { resolve } = require('node:path');
const { pathToFileURL } = require('node:url');
const { chromium } = require('playwright');

async function main() {
  const url = process.argv[2] || pathToFileURL(resolve(__dirname, '../_build/index.html')).href;
  const browser = await chromium.launch({ executablePath: process.env.CHROMIUM });
  try {
    for (const javaScriptEnabled of [true, false]) {
      const page = await browser.newPage({ javaScriptEnabled });
      // Exercise the real click handler without writing to the system clipboard.
      await page.addInitScript(() => Object.defineProperty(navigator, 'clipboard', {
        value: { writeText: async value => { window.copied = value; } }
      }));
      await page.goto(url);
      const codes = page.locator('.quick-install pre code');
      const buttons = page.locator('.quick-install button');
      assert.equal(await codes.count(), 4);
      assert.equal(await buttons.count(), javaScriptEnabled ? 4 : 0);
      assert.equal(await page.locator('.value-flow li').count(), 3);
      assert.ok(await page.locator('.value-flow').isVisible());
      assert.match(await page.locator('.value-flow').textContent(), /00417.*cartons/s);
      const sample = page.locator('details .language-python');
      assert.ok(await sample.isHidden());
      await page.locator('details:has(.language-python) > summary').click();
      assert.ok(await sample.isVisible());
      assert.match(await sample.textContent(), /llmserde\.parse_with_report/);
      assert.ok(await page.locator('[data-case="competing_actions"] .returned-value').isVisible());
      const envelope = page.locator('.raw-envelope');
      assert.ok(await envelope.isHidden());
      await page.locator('details:has(> .raw-envelope) > summary').click();
      assert.ok(await envelope.isVisible());
      for (const [width, height] of [[1440,900], [1280,720], [1024,768], [900,768], [601,820], [390,844], [320,640]]) {
        await page.setViewportSize({ width, height });
        const layout = await page.evaluate(() => ({
          overflow: document.documentElement.scrollWidth - innerWidth,
          exampleEnd: document.querySelector('.value-flow li:last-child').getBoundingClientRect().bottom + scrollY,
          exampleOverflow: Array.from(document.querySelectorAll('.value-flow pre')).some(pre => pre.scrollWidth > pre.clientWidth),
          commands: Array.from(document.querySelectorAll('.quick-install pre'), pre => ({
            end: pre.getBoundingClientRect().bottom + scrollY, overflow: pre.scrollWidth - pre.clientWidth
          }))
        }));
        assert.equal(layout.overflow, 0, JSON.stringify({ width, layout }));
        assert.equal(layout.exampleOverflow, false);
        if (width >= 1024) assert.ok(layout.exampleEnd <= height, JSON.stringify({ width, layout }));
        for (const command of layout.commands) assert.equal(command.overflow, 0, String(width));
        const firstScreen = layout.commands.filter(c => c.end <= height).length;
        assert.ok(firstScreen >= (width >= 1024 ? 4 : 1), JSON.stringify({ width, layout }));
        console.log(width, javaScriptEnabled, 'commands on first screen', firstScreen);
        if (javaScriptEnabled) {
          for (let i = 0; i < 4; ++i) {
            await buttons.nth(i).click({ timeout: 3000 });
            assert.equal(await page.evaluate(() => window.copied), await codes.nth(i).textContent());
          }
        }
      }
      await page.close();
    }
  } finally {
    await browser.close();
  }
}
main().catch(error => { console.error(error); process.exitCode = 1; });
