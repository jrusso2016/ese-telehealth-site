# ESE Telehealth website (esetelehealth.com)

The new esetelehealth.com: a static site served by a Cloudflare Worker. It replaces the WordPress site on Flywheel.
**The live domain still points at Flywheel.** It moves here only when John says go.

Design: Look 1 "Schoolhouse" (picked by John, Dec 11 2026), a sister to the ESE Mental Health site.

## How it works
- `build.py` holds all the words, links, prices and styles. Edit it, run `python3 build.py`, and it rewrites `site/`.
- `site/` is what the Worker serves. Commit it along with your change.
- `source/` holds the logo, the white logo and the hero photo.
- `wrangler.jsonc` tells Cloudflare to serve `site/` (no server code), `site/404.html` for unknown pages, and `/care` for `care.html`.
- `site/_redirects` sends the old WordPress addresses (`/telehealth-for-schools/`, `/quick-pay/`, `/registration/` and so on) to the new pages or the same JotForms.
- `site/_headers` sets security headers and, while staging, `X-Robots-Tag: noindex`.

Try it on your computer: `npm install`, then `npm run dev`, and open http://localhost:8787.

## Search engines and AI assistants
Every page has a title, description, canonical link and Open Graph tags, plus schema.org data (`MedicalOrganization` on every page, `FAQPage` on FAQ and Schools, and breadcrumbs). There's also `sitemap.xml`, `robots.txt` and `llms.txt`, a plain summary for AI assistants.
While `STAGING = True` in `build.py`, robots.txt, a meta tag and a header keep every crawler out.

## Launch checklist (not done yet, needs John)
1. Set `STAGING = False` in `build.py`, run `python3 build.py`, and merge.
2. In Cloudflare, add `esetelehealth.com` and `www.esetelehealth.com` as Custom Domains on the `ese-telehealth` Worker. This moves DNS off Flywheel.
3. Old blog posts (Lake Oconee, Dooly County, and others) live on WordPress. Copy them over, or drop the News links before switching.
4. Submit `https://www.esetelehealth.com/sitemap.xml` in Google Search Console and Bing Webmaster Tools.

## Facts used (from the live site, Dec 11 2026)
$65 first visit, $45 after, or private insurance (copay). 866-687-5534 general line, 877-755-2212 support and visit questions (8 AM to 5 PM Eastern), fax 855-674-1837, info@esetelehealth.com.
Forms are the same JotForms the WordPress site uses (individual visit, Door Controls USA employees, other medical forms, support request, Quick Pay, Spanish), plus the Prognocis patient portal and the HubSpot demo calendar.
