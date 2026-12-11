# CLAUDE.md: ESE Telehealth website

- A static site served by a Cloudflare Worker (static assets, no server code). `build.py` writes `site/`, and both get committed. No framework. npm is only for wrangler.
- `LIVE_LOOK` in build.py is the published design (1 = Schoolhouse). The other looks stay in the file. `STAGING = True` until John launches.
- Every change goes on a `claude/<topic>` branch with a PR. John merges. Never push to main.
- Only real ESE facts: wording comes from the live esetelehealth.com or from facts John confirmed. Don't invent prices, numbers, testimonials or claims.
- No patient information anywhere. Forms stay on JotForm and the Prognocis portal. This site collects nothing.
- Don't touch DNS, Flywheel or the esetelehealth.com domain without John's go-ahead.
- Anything John has to do in Cloudflare or GitHub gets numbered steps with copy-paste blocks.
- Check every change with `npx wrangler dev` plus Playwright screenshots at desktop and phone width. Nothing should scroll sideways, and the JSON-LD must parse.
- Sister site: the ESE Mental Health mockup is in the ese-dashboard repo (`public/tech/homepage-preview/`). The 6-look telehealth mockup is in `public/tech/telehealth-preview/` there.
