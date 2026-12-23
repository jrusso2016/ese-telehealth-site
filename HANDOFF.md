# Handoff: new esetelehealth.com

Updated Dec 23, 2026, for John Russo and Randy (CTO / platform directors at ESE). Owners: Wayne and Wendy.
Repo `jrusso2016/ese-telehealth-site` (public on GitHub as of Dec 23: no names, keys or internal details in commits). Rules for every session are in CLAUDE.md.

## Status
- Staging: https://ese-telehealth.randy-e02.workers.dev/ (Worker `ese-telehealth`, noindex on). The Worker is set up with this repo in Cloudflare (branch `main`, no build command, deploy `npx wrangler deploy`), but merges don't start a build: Cloudflare has never posted a check on a commit here, and PRs #2, #3, #4, #6 and #7 got no build of their own (checked Dec 23). Most likely the Cloudflare Workers and Pages app on GitHub isn't allowed to see this repo. Fix: github.com/settings/installations → Cloudflare Workers and Pages → Configure → Repository access → add `ese-telehealth-site`. Working = a Cloudflare check on the newest `main` commit.
- Merged: PR #1 (Spanish /es/ page, accessibility fixes + axe Action), #2 (patient FAQ, 14 topics), #3 (website edits: the Worker fills in changes approved on the ESE dashboard), #4 (Dec 20, blue palette + review fixes, below).
- #6 (merged Dec 23): Blend 2 on all 32 pages + 404.
- #7 (merged Dec 23): Help & FAQ button on every page.
- #5 (Dec 21): parity with ese-dashboard PR #245. 32 pages + 404: new About Us, Contact, Request a demo, Forms hub and 5 form pages (visit, Door Controls USA employees, other medical forms, support request, Quick Pay), each with a dashed JotForm placeholder + paste-ready HIPAA iframe comment + phone/email fallback; Spanish twins of every page under /es/ (self-contained); 8-item menu; relative links; no links to the old WordPress site, JotForm or HubSpot; ESE Mental Health links → www.esementalhealth.com hub; approved HIPAA/FERPA privacy line; 63 redirects for old WordPress paths; sitemap + llms.txt list every page; News section removed (old posts redirect). axe-core 0 on all pages at 1280/390.
- PR #4 (merged) matched the new ESE Mental Health and Ambassadors sites (ese-dashboard PR #240): ESE blue palette, leadership facts, 988 bar on every page, Book a visit buttons, MedicalClinic code with hours and both addresses, FAQ code on every page with questions, share previews, GaDOE band (ESE Mental Health only), insurance plan list part, copay assistance, latest `site_content_apply.js`. axe-core: 0 problems at 1280 and 390 px.

## Decisions
- Design: Blend 2 on all three ESE sites (Dec 23), replacing Look 1 "Schoolhouse". Blues and neutrals only.
- Crisis wording is final (Dec 23): copy it, never rewrite it.
- Hosting: Cloudflare Worker with static assets. Don't touch DNS, Flywheel or the esetelehealth.com domain without John's go-ahead.
- Door Controls USA employee option stays on the public Start page (John, Dec 11).
- All ESE staff may see previews. Every change on a `claude/<topic>` branch + PR; John or Randy merges. No patient or student information anywhere. Secrets only in Cloudflare settings.
- Spanish: John reviews all Spanish wording (he is fluent).

## Facts used
- Prices: $65 first visit, $45 after, or the insurance copay. "Most major plans", never "all". Copay assistance program: running.
- Phones: 866-687-5534 general; 877-755-2212 support and visit questions. Fax 855-674-1837. Email info@esetelehealth.com.
- Hours: Monday–Friday, 8:00 a.m.–5:00 p.m. Eastern.
- Addresses: office 1539 Old Valdosta Road, mail 1523 Old Valdosta Road, Ray City, GA 31645.
- GaDOE: ESE Mental Health LLC is "included on GaDOE's Telehealth Vendor List for Student Mental Health Services". Never "approved vendor" / "GaDOE approved"; ESE Telehealth is not on the list.
- MWC of GA: never mentioned.
- Testimonials: Brooks (approved), Tucker, Smith (from the ESE Mental Health mockup).

## Still open
1. Randy's ESE Telehealth insurance plan list → type it into "Insurance plans we take" on the dashboard (Websites → Edit), or send it and it goes into build.py.
2. "24/7 access to board-certified doctors" (Businesses page): Randy to confirm.
3. The 4 old WordPress blog posts: the News links are gone (Dec 21) and the old post addresses redirect to /schools or /business. Move the posts onto the site later if wanted.
4. John reads the Spanish: the Dec 20 lines plus every new Spanish page from Dec 21 (care, schools, business, start, support, FAQ, about, contact, forms, demo). Hours now read "lunes a viernes, de 8:00 a. m. a 5:00 p. m., hora del Este" (no parentheses). The Spanish FAQ is shorter than the English one (the 14-topic patient FAQ isn't translated).
7. JotForms: John pastes each styled HIPAA form into its placeholder (README "Putting the JotForms in"). Still to decide: a JotForm for Request a demo (old site used HubSpot) and for the Contact page (no form today).
8. Dashboard Websites → Edit reads only home, FAQ and /es/ for the telehealth site; the new pages carry the same shared parts (phones, email, hours, notice), so the Worker fills them in, but they don't appear as separate pages in the editor.
5. Home photo: the mockup's family photo waits on its license; the site uses its existing student photo.
6. ese-dashboard `scripts/test_site_content.mjs`: the telehealth preview test expects an hours change to preview on faq.html; hours are now in every footer, so the preview opens the home page. Loosen that assertion in the dashboard repo.

## Launch (only on John's go)
1. Set `STAGING = False` in build.py, run `python3 build.py`, merge. This removes noindex (meta + header) and opens robots.txt. robots.txt, sitemap.xml and llms.txt are already at the site root.
2. Cloudflare: add `esetelehealth.com` and `www.esetelehealth.com` as Custom Domains on the `ese-telehealth` Worker (the domain must be on Cloudflare DNS). This is the DNS move off Flywheel.
3. Submit https://www.esetelehealth.com/sitemap.xml to Google Search Console and Bing Webmaster Tools.
4. Retire Flywheel.
