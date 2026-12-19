/**
 * ESE Telehealth site Worker.
 * Serves the static pages in ./site and fills in the website edits that office staff typed on the ESE dashboard
 * (Tech & devices → Websites → Edit) and an admin approved. Only the parts marked data-ese-edit="…" in build.py
 * can change: the notice banner, phone numbers, email, office hours and FAQ answers.
 *
 *   values: GET https://hooks.esenetworks.net/hooks/site-content?site=esetelehealth&lang=en|es → { values: { key: text } }
 *   site_content_apply.js is a copy of the dashboard's functions/_shared/site_content_apply.js: keep them the same.
 *
 * If the dashboard can't be reached or answers slowly, the page goes out with its own wording.
 * Nothing is collected here: the Worker only reads the published wording.
 */
import { applyContent } from "./site_content_apply.js";

const DEFAULT_SOURCE = "https://hooks.esenetworks.net/hooks/site-content?site=esetelehealth";
const CACHE_SECONDS = 60;

async function publishedValues(env, lang, ctx) {
  const base = String(env.SITE_CONTENT_URL || DEFAULT_SOURCE);
  const url = base + (base.includes("?") ? "&" : "?") + "lang=" + lang;
  const cache = caches.default;
  const key = new Request(url);
  let res = await cache.match(key);
  if (!res) {
    const ctl = new AbortController();
    const t = setTimeout(() => ctl.abort(), 2500);
    try {
      res = await fetch(url, { headers: { accept: "application/json" }, signal: ctl.signal });
    } finally { clearTimeout(t); }
    if (!res.ok) return {};
    const copy = new Response(res.clone().body, { headers: { "content-type": "application/json", "cache-control": "public, max-age=" + CACHE_SECONDS } });
    ctx.waitUntil(cache.put(key, copy));
  }
  const data = await res.json();
  return data && typeof data.values === "object" && data.values ? data.values : {};
}

export default {
  async fetch(request, env, ctx) {
    const res = await env.ASSETS.fetch(request);
    if (request.method !== "GET" || res.status !== 200) return res;
    if (!/text\/html/i.test(res.headers.get("content-type") || "")) return res;
    if (String(env.SITE_EDITS || "on") === "off") return res;
    const lang = new URL(request.url).pathname.startsWith("/es/") || new URL(request.url).pathname === "/es" ? "es" : "en";
    let values;
    try { values = await publishedValues(env, lang, ctx); } catch (e) { return res; }
    if (!values || !Object.keys(values).length) return res;
    const html = await res.text();
    let out;
    try { out = applyContent(html, values); } catch (e) { out = html; }
    const h = new Headers(res.headers);
    h.delete("content-length");
    h.delete("etag");
    h.set("cache-control", "public, max-age=0, must-revalidate");
    return new Response(out, { status: 200, headers: h });
  },
};
