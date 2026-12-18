#!/usr/bin/env node
// Accessibility check: runs axe-core (the WCAG engine behind Lighthouse and many audit tools) on each
// page at desktop (1280px) and phone (390px) width, against WCAG 2.0/2.1/2.2 A and AA plus best practices.
// Prints each problem and exits 1 if any page has one, so a pull request check turns red.
//   npm i --no-save playwright axe-core    (in a cloud session Playwright is already installed)
//   node scripts/check_a11y.cjs http://localhost:8765/tech/homepage-preview/ ...
// For a by-hand look at any live page, WebAIM's WAVE (wave.webaim.org) shows the same kinds of problems on the page.
const { chromium } = require('playwright');
const fs = require('fs');
const axeSrc = fs.readFileSync(require.resolve('axe-core/axe.min.js'), 'utf8');
const TAGS = ['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa', 'wcag22aa', 'best-practice'];

(async () => {
  const urls = process.argv.slice(2);
  if (!urls.length) { console.error('Give one or more page addresses.'); process.exit(2); }
  const browser = await chromium.launch();
  let problems = 0;
  for (const url of urls) {
    for (const width of [1280, 390]) {
      const page = await browser.newPage({ viewport: { width, height: 900 } });
      const res = await page.goto(url, { waitUntil: 'networkidle' });
      if (!res || !res.ok()) { console.log(`✗ ${url} (${width}px): page did not load`); problems++; await page.close(); continue; }
      await page.addScriptTag({ content: axeSrc });
      const r = await page.evaluate(async (tags) => axe.run(document, { runOnly: { type: 'tag', values: tags } }), TAGS);
      const sideways = await page.evaluate(() => document.documentElement.scrollWidth > window.innerWidth + 1);
      const n = r.violations.reduce((t, v) => t + v.nodes.length, 0) + (sideways ? 1 : 0);
      problems += n;
      console.log(`${n ? '✗' : '✓'} ${url} (${width}px): ${n} problem${n === 1 ? '' : 's'}`);
      if (sideways) console.log('   page scrolls sideways');
      for (const v of r.violations) {
        console.log(`   [${v.impact}] ${v.id}: ${v.help} (${v.helpUrl})`);
        for (const node of v.nodes.slice(0, 5)) console.log(`      ${node.target.join(' ')}`);
      }
      await page.close();
    }
  }
  await browser.close();
  console.log(problems ? `\n${problems} accessibility problem(s) found.` : '\nNo accessibility problems found.');
  process.exit(problems ? 1 : 0);
})();
