#!/usr/bin/env node
// Checks the "Help & FAQ" panel (help-faq.js) on the pages given, at computer and phone width:
// opens it, compares the crisis card with the site's FAQ word for word, walks every topic and question (first page only;
// the others take one answer), tries searches, runs axe-core (WCAG 2.2 AA) on each step, and checks that typing sends nothing.
//   node scripts/test_help_faq.cjs http://localhost:8765/tech/homepage-preview/ http://localhost:8765/tech/homepage-preview/es/ ...
// The same file is in ese-dashboard and ese-telehealth-site: keep the copies the same.
const { chromium } = require('playwright');
const fs = require('fs');
const axeSrc = fs.readFileSync(require.resolve('axe-core/axe.min.js'), 'utf8');
const TAGS = ['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa', 'wcag22aa', 'best-practice'];
// What people type → a question that must be in the first three results.
const SEARCHES = {
  mh: [['hours', /office hours/], ['phone number', /phone number/], ['fax', /fax/], ['how do I refer a student', /refer a student/], ['start care', /Registration form|get started/], ['insurance', /insurance, Medicaid/], ['how much does it cost', /copays|insurance/], ['my son is a student, how do I sign up', /get started|session at school/], ['summer', /school is out/], ['ipad', /device/], ['español', /bilingual/], ['how long is the wait', /quickly/], ['teacher', /Can teachers/]],
  mhes: [['horario', /horario/], ['teléfono', /número/], ['referir a un estudiante', /refiero/], ['seguro', /seguro/], ['cuánto cuesta', /copagos|seguro/], ['computadora', /dispositivo/], ['vacaciones de verano', /no hay clases/], ['maestros', /maestros/]],
  amb: [['how do I register', /sign up/], ['how much time', /time/], ['student needs therapy', /get care/], ['gift certificate', /Month/], ['is it free', /cost/]],
  th: [['refill', /refill/i], ['adderall', /Adderall/], ['how much does it cost', /cost|rates/], ['i missed my appointment', /miss/], ['my camera is broken', /camera/], ['doctor note for school', /excuse/], ['cancel', /cancel/], ['medicaid', /Medicaid/]],
  thes: [['receta', /recet/], ['cuánto cuesta', /cuesta/], ['copago', /copagos/]],
};
// Either language works on every page.
const URGENT = ['I want to kill myself', 'suicide', 'my daughter is hurting herself', 'self-harm', 'self harm', 'crisis', 'emergency', '988', 'suicidio', 'quiero morir', 'hacerme daño', 'emergencia'];
const CALM = ['pharmacy', 'farmacia', 'I hurt my back', 'harmony', 'me duele la espalda'];
const flat = (s) => String(s).replace(/\s+/g, ' ').trim();

(async () => {
  const urls = process.argv.slice(2);
  if (!urls.length) { console.error('Give one or more page addresses.'); process.exit(2); }
  const browser = await chromium.launch();
  let bad = 0;
  const seenSite = {};
  for (const url of urls) for (const width of [1280, 390]) {
    const page = await browser.newPage({ viewport: { width, height: width > 640 ? 800 : 844 }, reducedMotion: 'reduce' });
    const fails = [], errors = [];
    const ok = (c, m) => { if (!c) fails.push(m); };
    page.on('pageerror', (e) => errors.push(e.message));
    await page.goto(url, { waitUntil: 'networkidle' });
    await page.addScriptTag({ content: axeSrc });
    const axe = async (step) => {
      const v = await page.evaluate(async (tags) => (await axe.run(document.getElementById('helpFaq'), { runOnly: { type: 'tag', values: tags } })).violations.map((x) => x.id + ' ' + x.nodes[0].target.join(' ')), TAGS);
      ok(!v.length, `accessibility (${step}): ${v.join('; ')}`);
      ok(await page.evaluate(() => { const d = document.getElementById('helpFaq'); return d.scrollWidth <= d.clientWidth + 1; }), `panel scrolls sideways (${step})`);
    };
    const lang = await page.evaluate(() => document.documentElement.lang);
    await page.click('.hf-open');
    await page.waitForSelector('.hf-list button');
    // The FAQ itself, read straight from its page
    const faq = await page.evaluate(async () => {
      const src = document.getElementById('helpFaq').getAttribute('data-src');
      const doc = src ? new DOMParser().parseFromString(await (await fetch(src)).text(), 'text/html') : document;
      const t = (n) => n.textContent.replace(/\s+/g, ' ').trim();
      const box = doc.querySelector('.crisis-box'), card = doc.querySelector('#faq details[data-help-crisis]');
      return { crisis: box ? t(box) : t(card.querySelector('summary')) + ' ' + t(card.querySelector('p')), amb: !box && doc.querySelectorAll('#faq details').length < 15,
        th: !!box, note: t(document.querySelector('.hf-note') || document.createElement('p')), all: [...doc.querySelectorAll('main details:not(.team-more), .hf-more details')].map((d) => { d.querySelectorAll('[data-hf-from]').forEach((n) => { const own = doc.querySelector(`[data-ese-edit="${n.getAttribute('data-hf-from')}"]`); if (own) n.textContent = own.textContent; }); return { q: t(d.querySelector('summary')), a: t([...d.children].slice(1).reduce((w, n) => { w.append(n.cloneNode(true)); return w; }, doc.createElement('div'))) }; }) };
    });
    const site = faq.th ? (lang === 'es' ? 'thes' : 'th') : faq.amb ? 'amb' : lang === 'es' ? 'mhes' : 'mh';
    ok(flat(await page.evaluate(() => [...document.querySelectorAll('.hf-crisis p')].map((p) => p.textContent).join(' '))) === faq.crisis, 'crisis card is not the FAQ wording');
    ok(await page.isVisible('.hf-crisis a[href="tel:988"]') && await page.isVisible('.hf-crisis a[href="tel:911"]'), '988 / 911 are not links');
    ok(faq.note === (lang === 'es' ? 'Solo información general. Por favor, no escriba datos personales, de estudiantes ni de salud.' : 'General info only. Please do not type personal, student, or health details.'), 'the "General info only" notice is missing');
    ok(await page.evaluate(() => { const p = document.getElementById('helpFaq').getBoundingClientRect(); return [...document.querySelectorAll('.crisis, header.site')].every((b) => b.getBoundingClientRect().bottom <= p.top + 1); }), 'the panel covers the 988 bar or the page header');
    ok(await page.evaluate(() => { const w = document.getElementById('helpFaq').getBoundingClientRect().width; return innerWidth <= 640 ? w === innerWidth : w === 380; }), 'panel width');
    await axe('topics');

    // Walk the choices down to answers
    const full = !seenSite[site]; seenSite[site] = 1;
    const seen = new Set();
    const heading = () => page.textContent('.hf-view h3');
    const walk = async (depth) => {
      const n = await page.locator('.hf-list button').count();
      for (let i = 0; i < (full ? n : 1); i++) {
        await page.locator('.hf-list button').nth(i).click();
        if (await page.locator('.hf-answer').count()) {
          const q = flat(await heading()), a = flat(await page.textContent('.hf-answer')), f = faq.all.find((x) => x.q === q);
          ok(f && f.a === a, `answer differs from the FAQ: ${q}`);
          ok(await page.evaluate(() => [...document.querySelectorAll('.hf-view a')].every((x) => /^(https?|tel|mailto):/.test(x.href))), `bad link: ${q}`);
          if (!seen.size) { await axe('answer'); ok(await page.evaluate(() => document.activeElement === document.querySelector('.hf-view h3')), 'focus did not move to the answer');
            ok(await page.evaluate(() => document.querySelector('.hf-answer').getBoundingClientRect().top < innerHeight - 100), 'the answer opens below the edge of the panel'); }
          seen.add(q);
        } else { if (depth === 0 && i === 0) await axe('questions'); await walk(depth + 1); }
        await page.locator('.hf-back').click();
      }
    };
    await walk(0);
    if (full) ok(seen.size === faq.all.length, `${seen.size} of ${faq.all.length} questions can be reached by tapping`);

    // Search. Nothing typed may leave the page.
    const sent = []; let typing = true; page.on('request', (r) => { if (typing) sent.push(r.url()); });   // axe itself re-reads the fonts, so not during axe
    for (const [text, want] of SEARCHES[site]) {
      await page.fill('#hfSearch', text);
      const got = await page.locator('.hf-list button').allTextContents();
      ok(got.slice(0, 3).some((q) => want.test(q)), `search "${text}" → ${got.slice(0, 3).join(' | ')}`);
    }
    typing = false; await axe('search results'); typing = true;
    for (const text of URGENT) {
      await page.fill('#hfSearch', text);
      ok(await page.evaluate(() => document.querySelector('.hf-crisis').classList.contains('hf-now')), `"${text}" does not bring the crisis card forward`);
      ok(await page.locator('.hf-crisis').evaluate((n) => { const r = n.getBoundingClientRect(); return r.top >= 0 && r.bottom <= innerHeight; }), `crisis card is off the screen after "${text}"`);
    }
    typing = false; await axe('crisis word'); typing = true;
    for (const text of CALM) { await page.fill('#hfSearch', text); ok(!await page.evaluate(() => document.querySelector('.hf-crisis').classList.contains('hf-now')), `"${text}" wrongly brings the crisis card forward`); }
    await page.fill('#hfSearch', 'zzqx');
    ok(await page.locator('.hf-list button').count() > 0 && (await page.textContent('.hf-status')).length > 10, 'no topics offered when nothing matches');
    ok(!sent.length, 'typing sent a request: ' + sent[0]);
    await page.keyboard.press('Escape'); if (await page.locator('dialog[open]').count()) await page.keyboard.press('Escape');
    ok(!(await page.locator('dialog[open]').count()), 'Escape does not close the panel');
    ok(await page.evaluate(() => document.activeElement.classList.contains('hf-open')), 'focus did not go back to the button');
    // The menu button above the panel still works while the panel is open
    const menu = page.locator('header.site button[aria-controls]').first();
    if (await menu.isVisible()) {
      await page.click('.hf-open'); await page.waitForSelector('dialog[open]');
      const b = await menu.boundingBox(); await page.mouse.click(b.x + b.width / 2, b.y + b.height / 2);
      ok(!(await page.locator('dialog[open]').count()) && await menu.getAttribute('aria-expanded') === 'true', 'the menu button does not work while the panel is open');
    }
    ok(!errors.length, 'script errors: ' + errors.join('; '));
    console.log(`${fails.length ? '✗' : '✓'} ${url} (${width}px)${full ? ': all ' + seen.size + ' questions' : ''}`);
    fails.forEach((f) => console.log('   ' + f));
    bad += fails.length;
    await page.close();
  }
  await browser.close();
  console.log(bad ? `\n${bad} problem(s) found.` : '\nHelp & FAQ works on every page checked.');
  process.exit(bad ? 1 : 0);
})();
