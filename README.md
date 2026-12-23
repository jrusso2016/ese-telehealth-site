# ESE Telehealth website (esetelehealth.com)

The new esetelehealth.com: a static site served by a Cloudflare Worker. It replaces the WordPress site on Flywheel.
**The live domain still points at Flywheel.** It moves here only when John says go.

Design: **Blend 2** (Dec 23 2026), the same look as the new ESE Mental Health and Ambassadors sites: ESE blue, white space, full-width bands. Its stylesheet is `BLEND2_CSS` in `build.py` (`LIVE_LOOK = 7`); the earlier looks stay in the file with their own colors.

## How it works
- `build.py` holds all the words, links, prices and styles. Edit it, run `python3 build.py`, and it rewrites `site/`.
- `site/` is what the Worker serves. Commit it along with your change.
- `source/` holds the logo, the white logo and the hero photo.
- `wrangler.jsonc` tells Cloudflare to serve `site/`, `site/404.html` for unknown pages, and `/care` for `care.html`.
- `src/worker.js` runs in front of the pages and fills in **website edits** (below). Everything else is passed straight through.
- `site/_redirects` sends the old WordPress addresses (`/telehealth-for-schools/`, `/quick-pay/`, `/registration/`, the 4 old blog posts and so on) to the new pages.
- Pages: Home, Our Care, For Schools, For Businesses, Book a visit (`/start`), Support & Pay, FAQ, About Us, Contact, Request a demo, Forms (`/forms/`) and one page per form (`/forms/visit/`, `/forms/employee/`, `/forms/medical-forms/`, `/forms/support-request/`, `/forms/quick-pay/`). Every page has a Spanish twin under `/es/`.
- Links between pages are relative, so the site works on the workers.dev preview, at the root of www.esetelehealth.com, or under a folder.
- `site/_headers` sets security headers and, while staging, `X-Robots-Tag: noindex`.

Try it on your computer: `npm install`, then `npm run dev`, and open http://localhost:8787.

## Website edits (office staff, from the ESE dashboard)
Office staff change a few marked parts of the site on the dashboard (Tech & devices → Websites → Edit); an admin approves each change, and it can be undone there. The marked parts are the notice banner, the main and visit phone numbers, the email, the office hours, the insurance plan list (`insurance-plans`, home page and Spanish page) and the FAQ answers (a part is marked `data-ese-edit="key"` in `build.py`, helper `ed()`).
- `src/worker.js` reads the approved wording from `https://hooks.esenetworks.net/hooks/site-content?site=esetelehealth&lang=en` (or `es` for `/es/`), keeps it 60 seconds, and fills it into the page with `src/site_content_apply.js`. That file is a copy of the dashboard's `functions/_shared/site_content_apply.js`: keep the two the same.
- Values are always written as plain text (no HTML), and the FAQ copy inside the schema.org code changes with them.
- If the dashboard is slow or down, the page goes out with its own wording.
- Optional Worker variables: `SITE_CONTENT_URL` (a different source), `SITE_EDITS = off` (stop filling in).
- A change made in `build.py` and a staff edit of the same part: the staff edit wins until someone presses Undo on the dashboard.
- This site shows no therapist photos or partner logos, so nothing here uses the `photo` or `logos` kinds (the copy of `site_content_apply.js` supports them anyway).
- FAQ answers that contain links (the patient FAQ answers with phone or form links) are not marked, so they can't be changed from the dashboard.

## Putting the JotForms in (John)
Each form page has a dashed placeholder box. Right above it in the HTML is a comment that starts `JOTFORM PLACEHOLDER`, with the iframe and the auto-resize script ready to paste.
1. In `build.py`, find `def jotform_slot` (it writes the box and the comment for every form page).
2. For a form that is ready, replace the box with the embed from the comment, with `PASTE_FORM_ID` swapped for the styled HIPAA form ID. Ask Claude to do it: "put form 1234567890 on the medical visit page (English and Spanish)".
3. Run `python3 build.py`, check the page, open a PR.
Form IDs in the comments are the old live forms, for reference only. No form answers are ever stored in this repo.

## Search engines and AI assistants
Every page has a title, description, canonical link and Open Graph tags, plus share previews (Open Graph + Twitter card with picture and alt text) and schema.org data (`MedicalClinic` on every page with phones, office hours and both addresses; `FAQPage` on every page that shows questions: home, Schools, Support, FAQ and Spanish; breadcrumbs). There's also `sitemap.xml`, `robots.txt` and `llms.txt`, a plain summary for AI assistants.
While `STAGING = True` in `build.py`, robots.txt, a meta tag and a header keep every crawler out.

## Launch checklist (not done yet, needs John)
1. Set `STAGING = False` in `build.py`, run `python3 build.py`, and merge. That removes noindex (meta tag + `X-Robots-Tag` header) and opens `robots.txt`. `robots.txt`, `sitemap.xml` and `llms.txt` are already written to the site root (`site/`), so there is nothing to copy.
2. In Cloudflare, add `esetelehealth.com` and `www.esetelehealth.com` as Custom Domains on the `ese-telehealth` Worker. This moves DNS off Flywheel.
3. Old blog posts (Lake Oconee, Dooly County, and others) live on WordPress. Copy them over, or drop the News links before switching.
4. Submit `https://www.esetelehealth.com/sitemap.xml` in Google Search Console and Bing Webmaster Tools.

## Facts used (live site Dec 11 2026, leadership answers Dec 20 2026)
$65 first visit, $45 after, or the insurance copay (most major plans; never "all"). Copay assistance program: running. 866-687-5534 general line, 877-755-2212 support and visit questions, fax 855-674-1837, info@esetelehealth.com. Office hours Monday–Friday, 8:00 a.m.–5:00 p.m. Eastern. Office 1539 Old Valdosta Road, mail 1523 Old Valdosta Road, Ray City, GA 31645.
GaDOE: only ESE Mental Health LLC is "included on GaDOE's Telehealth Vendor List for Student Mental Health Services" (Schools page band). Never "approved vendor" or "GaDOE approved", and never say ESE Telehealth is on the list. MWC of GA is not mentioned anywhere.
Forms are the same JotForms the WordPress site uses (individual visit, Door Controls USA employees, other medical forms, support request, Quick Pay, Spanish), plus the Prognocis patient portal and the HubSpot demo calendar.
