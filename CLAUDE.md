# CLAUDE.md: ESE Telehealth website

- A static site served by a Cloudflare Worker. `src/worker.js` only fills in website edits approved on the ESE dashboard (parts marked `data-ese-edit` in build.py via `ed()`; `src/site_content_apply.js` = copy of the dashboard's `functions/_shared/site_content_apply.js`, keep them the same). README "Website edits". `build.py` writes `site/`, and both get committed. No framework. npm is only for wrangler.
- `LIVE_LOOK` in build.py is the published design (1 = Schoolhouse). The other looks stay in the file. `STAGING = True` until John launches.
- Every change goes on a `claude/<topic>` branch with a PR. John merges. Never push to main.
- Only real ESE facts: wording comes from the live esetelehealth.com or from facts John confirmed. Don't invent prices, numbers, testimonials or claims.
- No patient information anywhere. Forms stay on JotForm and the Prognocis portal. This site collects nothing.
- Don't touch DNS, Flywheel or the esetelehealth.com domain without John's go-ahead.
- Anything John has to do in Cloudflare or GitHub gets numbered steps with copy-paste blocks.
- Check every change with `npx wrangler dev` plus Playwright screenshots at desktop and phone width. Nothing should scroll sideways, and the JSON-LD must parse.
- Sister site: the ESE Mental Health mockup is in the ese-dashboard repo (`public/tech/homepage-preview/`). The 6-look telehealth mockup is in `public/tech/telehealth-preview/` there.
- Spanish: `es/index.html` (served at /es/) is one Spanish page built by `home_es()` from `*_ES` constants (`STEPS_ES`, `SERVICES_ES`, `PRICES_ES`, `FAQ_ES`, ...). When an English fact changes, change the Spanish one too. Every page has an Español / English switch in the top bar; the home pages carry hreflang links. Forms in Spanish = `L['spanish']` (JotForm); ESE Mental Health in Spanish = `L['mh_es']`.
- Accessibility: `node scripts/check_a11y.cjs <urls>` runs axe-core (WCAG 2.2 AA + best practice) at 1280px and 390px and fails on any problem or sideways scroll. The "Website accessibility" GitHub Action runs it on every PR. Keep it at 0. Footer headings are h2 (styled small), the top bar is a labelled region.
- FAQ page (`faq.html`): the patient FAQ is `patient_faq.py` (`PATIENT_FAQ`, 14 topics, answers from Kim Harris and the front office, Dec 18 2026), then the old live-site general questions (`FAQ_GENERAL_KEEP`) and school sick visits (`FAQ_SCHOOL`). Answers may hold tokens `{CALL}`, `{START}`, `{PRICES}`, `{PAY}`, `{CRISIS}`, `{HOURS}` (`faq_fill`). Search box + topic chips, 988/911 box at the top. `STAFF_NOTES` show only while `STAGING` is True. Change answers only with staff sign-off; the crisis section waits for Erin.
