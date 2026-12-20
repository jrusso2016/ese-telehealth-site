/**
 * Website edits (Websites → Edit): find and fill the parts of a site page that office staff may change.
 * No imports, so the ESE Telehealth site's Worker can use a copy of this file as is (workers/site-content/).
 *
 * A changeable part is any element with  data-ese-edit="<key>"  (plus data-ese-label="<what staff see>" and an
 * optional data-ese-kind):  text (default) · long (line breaks kept) · phone (also sets href="tel:") ·
 * email (also sets href="mailto:") · notice (a banner: shown when filled, hidden when empty) ·
 * tags (comma-separated → one <span> each) · photo (a therapist picture: the value is its address on
 * https://hooks.esenetworks.net/hooks/site-photo/…, shown as <img>) · logos (partner logos: one line per logo,
 * "<picture address> | <school or district name>", drawn as <div><img alt="<data-ese-alt>: name"></div>; the address is
 * the page's own assets/partners/… file or an uploaded one on site-photo). Values are plain text: always escaped, never HTML.
 * When an edited text also appears in the page's schema.org code (FAQ answers), that copy is changed too.
 */

const ATTR = (name) => new RegExp("\\s" + name + "\\s*=\\s*\"([^\"]*)\"", "i");
const OPEN = /<([a-zA-Z][a-zA-Z0-9]*)\b([^>]*\sdata-ese-edit\s*=\s*"[^"]+"[^>]*)>/g;

export function escHtml(s) {
  return String(s == null ? "" : s).replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[c]);
}
export function plainText(inner) {
  return String(inner || "")
    .replace(/<br\s*\/?>/gi, "\n")
    .replace(/<[^>]+>/g, " ")
    .replace(/&#x([0-9a-f]+);/gi, (m, h) => String.fromCodePoint(parseInt(h, 16))).replace(/&#(\d+);/g, (m, d) => String.fromCodePoint(Number(d)))
    .replace(/&nbsp;/g, " ").replace(/&amp;/g, "&").replace(/&lt;/g, "<").replace(/&gt;/g, ">").replace(/&quot;/g, '"')
    .replace(/[ \t]+/g, " ").replace(/ *\n */g, "\n").trim();
}

/** Every changeable part on the page: [{ key, label, kind, start, openEnd, closeStart, end, inner, text }]. */
export function findBlocks(html) {
  const out = [];
  OPEN.lastIndex = 0;
  let m;
  while ((m = OPEN.exec(html))) {
    const tag = m[1].toLowerCase(), attrs = m[2];
    const key = (attrs.match(ATTR("data-ese-edit")) || [])[1];
    if (!key) continue;
    // Find the matching close tag, counting nested tags of the same name.
    const re = new RegExp("<(/?)" + tag + "\\b[^>]*>", "gi");
    re.lastIndex = m.index + m[0].length;
    let depth = 1, t, closeStart = -1, end = -1;
    while ((t = re.exec(html))) {
      if (t[1]) depth--; else if (!/\/>$/.test(t[0])) depth++;
      if (depth === 0) { closeStart = t.index; end = t.index + t[0].length; break; }
    }
    if (closeStart < 0) continue;
    const inner = html.slice(m.index + m[0].length, closeStart);
    const kind = ((attrs.match(ATTR("data-ese-kind")) || [])[1] || "text").toLowerCase();
    const label = plainText((attrs.match(ATTR("data-ese-label")) || [])[1] || key);
    const text = kind === "logos" ? logoLines(inner) : kind === "photo" ? ((inner.match(/<img\b[^>]*\ssrc="([^"]+)"/i) || [])[1] || "") : kind === "tags" ? Array.from(inner.matchAll(/<span\b[^>]*>([\s\S]*?)<\/span>/gi), (x) => plainText(x[1])).filter(Boolean).join(", ") : plainText(inner);
    out.push({ key, label, kind, tag, start: m.index, openEnd: m.index + m[0].length, closeStart, end, open: m[0], inner, text });
  }
  return out;
}

const PHONE_RE = /^[0-9 ()+.\-]{7,20}$/;
const EMAIL_RE = /^[^\s@<>"]+@[^\s@<>"]+\.[a-z]{2,}$/i;
export const PHOTO_BASE = "https://hooks.esenetworks.net/hooks/site-photo/";
const PHOTO_RE = /^https:\/\/hooks\.esenetworks\.net\/hooks\/site-photo\/[a-z0-9]{16,40}\.(jpg|png)$/;
const LOGO_FILE_RE = /^assets\/partners\/[A-Za-z0-9._-]{1,120}\.(png|jpe?g|webp|svg)$/;
export const MAX_LOGOS = 30;
/** Logo list from the page: "address | name" per line (the name is the alt text after its "…logo:" prefix). */
function logoLines(inner) {
  return Array.from(String(inner).matchAll(/<img\b([^>]*)>/gi), (x) => {
    const src = ((x[1].match(ATTR("src")) || [])[1] || "").trim().replace(/^(\.\.\/)+/, "");   // the Spanish page says ../assets/
    const alt = plainText((x[1].match(ATTR("alt")) || [])[1] || "");
    const name = alt.indexOf(":") >= 0 ? alt.slice(alt.indexOf(":") + 1).trim() : "";
    return src ? src + " | " + name : "";
  }).filter(Boolean).join("\n");
}
/** Parses a logos value into [{ src, name }]. */
export function parseLogos(value) {
  return String(value == null ? "" : value).split(/\r?\n/).map((l) => l.trim()).filter(Boolean).map((l) => {
    const i = l.indexOf("|");
    return i < 0 ? { src: l.trim(), name: "" } : { src: l.slice(0, i).trim(), name: l.slice(i + 1).trim() };
  });
}
/** Checks a typed value for its kind. Returns an error sentence, or "". */
export function checkValue(kind, value) {
  const v = String(value == null ? "" : value);
  if (kind === "logos") {
    if (v.length > 6000) return "That list is too long.";
    const list = parseLogos(v);
    if (!list.length) return "Keep at least one logo.";
    if (list.length > MAX_LOGOS) return "That is too many logos (" + MAX_LOGOS + " at most).";
    for (const l of list) {
      if (!LOGO_FILE_RE.test(l.src) && !PHOTO_RE.test(l.src)) return "One of the logos isn't a picture the page can show. Upload it again.";
      if (!l.name) return "Type the school or district name for every logo (people using screen readers and search engines read it).";
      if (l.name.length > 120) return "One of the names is too long (120 characters at most).";
    }
    return "";
  }
  if (v.length > 2000) return "That is too long (2,000 characters at most).";
  if (kind === "photo") return PHOTO_RE.test(v.trim()) ? "" : "Choose a photo to upload.";
  if (kind === "phone" && !PHONE_RE.test(v.trim())) return "Type a phone number, for example 877-755-2212.";
  if (kind === "email" && !EMAIL_RE.test(v.trim())) return "Type an email address, for example info@esementalhealth.com.";
  if (kind !== "notice" && kind !== "tags" && !v.trim()) return "It can't be empty. To put the page's own wording back, use Undo.";
  return "";
}
function telHref(v) {
  let d = String(v).replace(/\D/g, "");
  if (d.length === 10) d = "1" + d;
  return "tel:+" + d;
}
function fill(b, value) {
  const v = String(value);
  let open = b.open, inner;
  if (b.kind === "long") inner = escHtml(v.trim()).replace(/\r?\n/g, "<br>");
  else if (b.kind === "photo") inner = PHOTO_RE.test(v.trim()) ? '<img src="' + escHtml(v.trim()) + '" alt="" width="240" height="240" loading="lazy" decoding="async">' : b.inner;
  else if (b.kind === "logos") {
    const prefix = ((b.open.match(ATTR("data-ese-alt")) || [])[1] || "Partner logo").trim();
    const base = ((b.inner.match(/\ssrc="((?:\.\.\/)*)assets\/partners\//) || [])[1]) || "";   // same folder depth as the page's own logos
    inner = "\n" + parseLogos(v).filter((l) => LOGO_FILE_RE.test(l.src) || PHOTO_RE.test(l.src)).slice(0, MAX_LOGOS)
      .map((l) => '        <div><img src="' + escHtml((LOGO_FILE_RE.test(l.src) ? base : "") + l.src) + '" alt="' + escHtml(prefix) + ": " + escHtml(l.name) + '" loading="lazy"></div>').join("\n") + "\n      ";
  }
  else if (b.kind === "tags") inner = v.split(",").map((x) => x.trim()).filter(Boolean).slice(0, 8).map((x) => "<span>" + escHtml(x) + "</span>").join("");
  else inner = escHtml(v.trim());
  if (b.kind === "phone") open = open.replace(/\shref\s*=\s*"tel:[^"]*"/i, ' href="' + telHref(v) + '"');
  if (b.kind === "email") open = open.replace(/\shref\s*=\s*"mailto:[^"?]*/i, ' href="mailto:' + escHtml(v.trim()));
  if (b.kind === "notice") open = v.trim() ? open.replace(/\shidden(\s*=\s*"[^"]*")?(?=[\s>])/i, "") : (/\shidden\b/i.test(open) ? open : open.replace(/>$/, " hidden>"));
  return open + inner + "</" + b.tag + ">";
}
function jsonInner(s) { return JSON.stringify(String(s)).slice(1, -1); }

/** Puts the published values into the page. values = { key: text } (a missing key keeps the page's wording). */
export function applyContent(html, values) {
  if (!values || !Object.keys(values).length) return html;
  const blocks = findBlocks(html).filter((b) => values[b.key] != null);
  if (!blocks.length) return html;
  let out = "", at = 0;
  const swaps = [];
  for (const b of blocks) {
    if (b.start < at) continue;   // nested inside a part already replaced
    out += html.slice(at, b.start) + fill(b, values[b.key]);
    at = b.end;
    if ((b.kind === "text" || b.kind === "long") && b.text.length >= 20) swaps.push([jsonInner(b.text), jsonInner(String(values[b.key]).trim())]);
  }
  out += html.slice(at);
  if (swaps.length) {
    out = out.replace(/(<script type="application\/ld\+json">)([\s\S]*?)(<\/script>)/g, (all, a, body, c) => {
      for (const [from, to] of swaps) body = body.split(from).join(to.replace(/</g, "\\u003c"));
      return a + body + c;
    });
  }
  return out;
}
