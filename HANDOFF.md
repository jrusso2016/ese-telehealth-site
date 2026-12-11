# Handoff: new esetelehealth.com (for a fresh Claude project)

Written Dec 11, 2026, for John Russo (CTO / platform director at ESE, with Randy). Owners: Wayne and Wendy.
Start a new project, upload **ese-telehealth-site.zip** (the full site source) and this file, and say "continue from HANDOFF.md".

## Goal
Replace www.esetelehealth.com (WordPress on Flywheel) with a static site on Cloudflare, styled like the ESE Mental Health mockup.

## Decisions John made
- **Design:** Round 1, Look 1, "Schoolhouse": ice-blue background, sunny yellow highlights, rounded cards, chunky buttons, Outfit + DM Sans fonts. It's the sister look to the ESE Mental Health mockup.
- **Repo:** its own **private** GitHub repo, `jrusso2016/ese-telehealth-site`, separate from the dashboard repo `jrusso2016/ese-dashboard`. **Not created yet.** Claude sessions can't create repos, so John creates it empty at https://github.com/new?name=ese-telehealth-site&visibility=private and then adds it to the new project.
- **Hosting:** a Cloudflare **Worker with static assets**, named `ese-telehealth`, deployed from GitHub with Workers Builds. Staging lives on the Worker's workers.dev address. Steps are in STAGING-SETUP.md.
- **Do not touch DNS, Flywheel or the esetelehealth.com domain without John's explicit go-ahead.**
- All ESE staff may see previews; don't lock them down. Make nothing public without asking.
- John's rules carried over from the dashboard: every change on a `claude/<topic>` branch with a PR, and John merges. No student or patient info anywhere. Secrets only in Cloudflare settings. Numbered copy-paste steps for anything John does in Cloudflare or GitHub.

## What's built (in the zip)
- `build.py` holds every word, link, price and style. `python3 build.py` writes `site/`. `LIVE_LOOK = 1` and `STAGING = True`.
- `site/` has 7 pages (/, /care, /schools, /business, /start, /support, /faq) plus 404.html, site.css, assets, sitemap.xml, robots.txt (blocks everything while staging), llms.txt, `_headers` (security headers, plus noindex while staging) and `_redirects` (old WordPress URLs go to new pages or the same JotForms).
- Search and AI basics: canonical links, Open Graph tags, and schema.org JSON-LD (MedicalOrganization on every page, FAQPage on /faq and /schools, breadcrumbs).
- `wrangler.jsonc` (Worker name `ese-telehealth`, assets `./site`, 404-page handling, auto trailing slash), `package.json` (wrangler 4), README.md (with a launch checklist), CLAUDE.md (rules for future sessions) and STAGING-SETUP.md (step-by-step Cloudflare setup).
- Tested with `wrangler dev`: every page returns 200, unknown pages return 404, /care.html redirects to /care, the old URLs redirect, the JSON-LD parses, and nothing scrolls sideways at phone width.
- The 6-look mockup (Looks 1, 2, 3, 1A, 1B, 1C) is staff-only at tools.esenetworks.net/tech/telehealth-preview/, built by `scripts/build_telehealth_preview.py` in ese-dashboard (PRs #202 and #203, merged).

## Facts used (all from the live site, read Dec 11 2026)
- Pricing: **$65 for a new patient, $45 after that**, or private insurance (pay the copay, ESE bills insurance, and anything unpaid is billed to the patient). No HSA payments directly yet.
- Phones: 866-687-5534 (header: questions and support), 877-755-2212 (Support page, plus visit questions 8 AM to 5 PM Eastern). Fax 855-674-1837. Email info@esetelehealth.com.
- After the form, the call back usually comes in under 10 minutes, and patients are typically seen within about 2 hours. Visits are with board-certified NPs supervised by physicians. 100% HIPAA compliant. No controlled substances from an electronic visit alone.
- Links: individual visit https://form.jotform.com/251674174157158; Door Controls USA employees https://form.jotform.com/210425363088150; other medical forms https://form.jotform.com/260145631396154; support request https://form.jotform.com/233515703436049; Quick Pay https://form.jotform.com/242533066757057; Spanish https://form.jotform.com/202304981977160; patient portal https://eseschoolsga.prognocis.com/prognocis/esenetworksllcClinicIndex.html; demo https://meetings.hubspot.com/bcoty; therapy https://esementalhealth.com/newpatient/; videos youtube bL561EdvqCg (explainer) and ACyzZp3I-cA (schools).
- Testimonials (the live testimonials page is empty, so these come from the ESE Mental Health mockup): Kristie L. Brooks, Ed.D. (Chattahoochee County superintendent; approved quote); Otho B. Tucker, Ph.D. (CEO, Lake Oconee Academy); Regina F. Smith (Rural Health Network Development Director).
- ESE company facts John confirmed earlier: mailing address 1523 Old Valdosta Road, Ray City, GA 31645; office 1539 Old Valdosta Rd (both correct). Don't mention the new governor or new state superintendent in public material.

## Unconfirmed (don't use until John confirms)
- An older preview used "$45 for every patient", "medication management $100 first / $85 follow-up", fax 877-366-9625 and support@esementalhealth.com. None of these appear on the live site.
- Whether the "Door Controls USA" employee option should stay on the public Start page. The live site has it.
- "24/7 access to board-certified doctors" (from the live Businesses page) is used as written.

## Next steps
1. John creates the empty repo and adds it to the new project. Claude unzips, then `git init -b main`, commits and pushes (the first push to empty main is OK; after that, branches and PRs).
2. John follows STAGING-SETUP.md Part B and gets the workers.dev staging address.
3. Review on staging. Wording fixes go in build.py, then rebuild.
4. Before DNS cutover: move the 4 WordPress blog posts (Lake Oconee Academy, 8 Ways School-Based Telemedicine, Dooly County High School, Ultimate Guide to Telehealth in Georgia) onto the new site, or drop the News links. The News cards currently link to the old WordPress URLs.
5. Launch (only on John's go): set `STAGING = False`, rebuild and merge. Add esetelehealth.com and www as Custom Domains on the Worker (the domain must be on Cloudflare DNS). Submit the sitemap to Google Search Console and Bing. Then retire Flywheel.
