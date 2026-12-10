import { chromium } from 'playwright';
import assert from 'node:assert/strict';
import AxeBuilder from '@axe-core/playwright';
import { mkdir } from 'node:fs/promises';
await mkdir('visual-report', { recursive: true });
const browser = await chromium.launch({ headless: true });
try {
  for (const mode of ['light', 'dark']) {
    for (const [name, width, height] of [['desktop', 1440, 900], ['mobile', 390, 844]]) {
      const context = await browser.newContext({ viewport: { width, height }, colorScheme: mode });
      const page = await context.newPage();
      const errors = [];
      page.on('pageerror', err => errors.push(err.message));
      for (const file of ['index.html', 'case-studies.html', 'visual-evidence.html']) {
        const response = await page.goto('http://127.0.0.1:8765/' + file);
        assert.equal(response.status(), 200);
        assert.equal(await page.locator('h1').count(), 1);
        const overflow = await page.evaluate(() => document.documentElement.scrollWidth > window.innerWidth + 1);
        assert.equal(overflow, false, file + ' horizontal overflow ' + name + ' ' + mode);
        const audit = await new AxeBuilder({ page }).withTags(['wcag2a','wcag2aa','wcag21a','wcag21aa']).analyze();
        assert.deepEqual(audit.violations.map(v => ({id:v.id, targets:v.nodes.map(n => n.target)})), [], file + ' accessibility violations');
        await page.screenshot({ path: 'visual-report/' + file.replace('.html','') + '-' + name + '-' + mode + '.png', fullPage: false });
      }
      assert.deepEqual(errors, []);
      await context.close();
    }
  }
} finally { await browser.close(); }
console.log('12 viewport/theme/page combinations passed including automated WCAG checks; screenshots captured.');
