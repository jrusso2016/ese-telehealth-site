# Put the new esetelehealth.com on a staging Worker (Cloudflare)

This gives the new site a test address like `https://ese-telehealth.<your-subdomain>.workers.dev`.
It changes nothing on Flywheel or the esetelehealth.com domain.

## Part A: GitHub (about 1 minute)
1. Open https://github.com/new?name=ese-telehealth-site&visibility=private
2. Leave it **Private**, with no README, .gitignore or license, and click **Create repository**.
3. Tell Claude in the project thread. Claude adds it to the project and pushes the site.

## Part B: Cloudflare (about 5 minutes, after Claude says the code is pushed)
1. Log in at https://dash.cloudflare.com and pick the ESE account (the same one that runs tools.esenetworks.net).
2. In the left menu, open **Workers & Pages** (under Compute), then click **Create application**.
3. Choose **Import a repository** (the GitHub option). If Cloudflare asks to connect GitHub, allow access to **jrusso2016/ese-telehealth-site**.
4. Pick **ese-telehealth-site** from the list.
5. Fill in the settings:
   - **Project / Worker name:** copy this exactly, because it must match `wrangler.jsonc`:
     ```
     ese-telehealth
     ```
   - **Build command:** leave it **empty**. The site is already built in `site/`.
   - **Deploy command:** keep the default:
     ```
     npx wrangler deploy
     ```
   - **Root directory:** leave as `/`. **Production branch:** `main`.
6. Click **Save and Deploy** and wait about a minute for the green check.
7. Open the address Cloudflare shows (ending in `.workers.dev`). That's the staging site. Share it with anyone; search engines are told to stay away.

Once the repo is connected this way, every merge to `main` redeploys staging by itself. Pull requests get their own preview address under **ese-telehealth → Previews**.

## Optional: staff-only staging
To make staging staff-only, open **Zero Trust → Access → Applications → Add an application → Self-hosted**, and use the `ese-telehealth.<subdomain>.workers.dev` hostname with the same ESE staff policy as tools.esenetworks.net. Skip this if outside people (designers, owners on personal emails) need to see it.

## Later: going live (only when John says go)
See "Launch checklist" in README.md. In short: turn off STAGING, then add `esetelehealth.com` and `www.esetelehealth.com` under **ese-telehealth → Settings → Domains & Routes → Add → Custom domain**. The domain has to be on Cloudflare DNS first.
