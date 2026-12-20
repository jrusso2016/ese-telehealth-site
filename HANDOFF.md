# Handoff: new esetelehealth.com

Updated Dec 20, 2026, for John Russo and Randy (CTO / platform directors at ESE). Owners: Wayne and Wendy.
Repo `jrusso2016/ese-telehealth-site` (private). Rules for every session are in CLAUDE.md.

## Status
- Staging: https://ese-telehealth.randy-e02.workers.dev/ (Worker `ese-telehealth`, Workers Builds from `main`, noindex on).
- Merged: PR #1 (Spanish /es/ page, accessibility fixes + axe Action), #2 (patient FAQ, 14 topics), #3 (website edits: the Worker fills in changes approved on the ESE dashboard).
- Open: **claude/blue-palette-review-fixes** (Dec 20): matches the new ESE Mental Health and Ambassadors sites (ese-dashboard PR #240): ESE blue palette, leadership facts, 988 bar on every page, Book a visit buttons, MedicalClinic code with hours and both addresses, FAQ code on every page with questions, share previews, GaDOE band (ESE Mental Health only), insurance plan list part, copay assistance, latest `site_content_apply.js`. axe-core: 0 problems at 1280 and 390 px.

## Decisions
- Design: Look 1 "Schoolhouse" (Dec 11) in the ESE blue palette (Dec 20: "go with the blue"). No gold, green or peach.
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
3. The 4 old WordPress blog posts: move them or drop the News links.
4. John reads the new Spanish lines (988 bar, footer, hours, "Reservar una consulta", plan list, copay help).
5. Crisis FAQ section: Erin to review (from Kim).
6. ese-dashboard `scripts/test_site_content.mjs`: the telehealth preview test expects an hours change to preview on faq.html; hours are now in every footer, so the preview opens the home page. Loosen that assertion in the dashboard repo.

## Launch (only on John's go)
1. Set `STAGING = False` in build.py, run `python3 build.py`, merge. This removes noindex (meta + header) and opens robots.txt. robots.txt, sitemap.xml and llms.txt are already at the site root.
2. Cloudflare: add `esetelehealth.com` and `www.esetelehealth.com` as Custom Domains on the `ese-telehealth` Worker (the domain must be on Cloudflare DNS). This is the DNS move off Flywheel.
3. Submit https://www.esetelehealth.com/sitemap.xml to Google Search Console and Bing Webmaster Tools.
4. Retire Flywheel.
