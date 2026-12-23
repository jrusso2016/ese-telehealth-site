/* "Help & FAQ": a guided way into the FAQ, on every page. Tap a topic, then a question, or search; you land on the
 * FAQ's own answer. No AI, nothing typed here is saved or sent.
 *
 * The same file runs on all three new ESE sites (see help-faq.css for where the copies live). Keep them the same.
 * There is no second copy of any answer: the questions are read from the FAQ page when the panel opens, so a change made
 * on the dashboard (Websites → Edit) shows here too.
 *
 * On the FAQ page:   <section data-help-topic="Paying for care" data-help-group="Optional first choice"
 *                             data-help-next="newpatient/|Start care">  with <details><summary>question</summary>answer</details>
 *                    (data-help-topic may also sit on single <details>: the same name makes one topic)
 *                    data-help-crisis on a topic or a <details>: a crisis answer, shown without a next-step button.
 *                    data-help-next on a single <details> replaces the topic's next step; data-help-words = extra search words.
 *                    data-hf-from="<key>" inside an answer shows that page's data-ese-edit="<key>" (hours, phones, email).
 * On every page:     <a class="hf-open" href="<FAQ page>">  (still a plain link if this script doesn't run)
 *                    <dialog class="hf" id="helpFaq" data-src="<FAQ page>">  (data-src empty = this is the FAQ page)
 *                    with .hf-crisis holding the site's own FAQ crisis answer, word for word, and .hf-foot (phone, email).
 *                    data-hf-from="<key>" on a part copies the words (and phone link) of data-ese-edit="<key>" on this page.
 */
(function () {
  "use strict";
  var ES = document.documentElement.lang === "es";
  var T = ES ? {
    search: "Escriba su pregunta o una palabra", hint: "Por ejemplo: seguro, costo, cita", pick: "O elija un tema", loading: "Cargando las preguntas…",
    back: "Atrás", all: "Todos los temas", none: "No encontramos esa pregunta. Pruebe con otra palabra o elija un tema.", one: "1 pregunta encontrada", many: " preguntas encontradas",
    results: "Preguntas que pueden ayudar", fail: "No pudimos cargar las preguntas.", open: "Abrir la página de preguntas"
  } : {
    search: "Type your question, or one word", hint: "For example: insurance, cost, appointment", pick: "Or choose a topic", loading: "Loading the questions…",
    back: "Back", all: "All topics", none: "We couldn't find that question. Try another word, or choose a topic.", one: "1 question found", many: " questions found",
    results: "Questions that may help", fail: "We couldn't load the questions.", open: "Open the FAQ page"
  };

  /* ---------- search: plain word matching with everyday synonyms ---------- */
  // Words people type → words the FAQ uses. Any word in a line finds the others, at half weight.
  var SAME = [
    "cost price pay payment money fee afford charge rate expensive cheap free",
    "bill billing invoice statement balance", "insurance medicaid medicare peachcare coverage cover plan network",
    "copay deductible coinsurance", "uninsured indigent",
    "appointment visit session schedule book booking", "cancel reschedule change", "late miss missed",
    "therapist counselor clinician provider doctor psychiatrist nurse", "therapy counseling",
    "medicine medication meds med prescription prescribe rx drug pill", "refill pharmacy",
    "child kid son daughter student teen teenager", "parent guardian mom dad mother father",
    "quick quickly soon fast long wait", "start started begin register registration enroll sign signup join",
    "private privacy confidential hipaa secret", "record records chart", "spanish bilingual espanol",
    "computer device phone tablet laptop ipad camera", "break summer holiday vacation winter", "teacher staff employee",
    "excuse note letter form paperwork", "video virtual online telehealth", "adderall vyvanse stimulant controlled xanax", "adhd add",
    "perk perks reward gift benefit discount hub", "time hours",
    "costo precio pagar pago dinero tarifa cuesta gratis", "factura cobro saldo", "seguro medicaid peachcare cobertura plan",
    "copago copagos", "cita consulta sesion programar reservar agendar", "terapeuta consejero proveedor doctor medico enfermera profesional",
    "medicina medicamento medicamentos receta recetar recetas farmacia", "hijo hija nino nina estudiante ninos", "padre madre tutor padres",
    "pronto rapido tiempo tardar", "comenzar comienzo empezar empieza registrar registro inscribo inscribirse", "privada privado privacidad confidencial",
    "computadora dispositivo telefono tableta camara", "vacaciones verano clases", "maestro maestros personal", "espanol bilingue bilingues"
  ].map(function (l) { return l.split(" ").map(stem); });
  var STOP = {};
  ("a an and are as at be by can could do does for from get got have how i if in is it me my need of on or our should so that the their there they this to us was we what when where which who why will with would you your am not any about ese " +
   "al como con cual cuando de del donde el en es esta este hay la las lo los me mi mis para pero por puede puedo que quien se si sin son su sus tengo tiene un una y yo necesito").split(" ").forEach(function (w) { STOP[w] = 1; });
  // Typing any of these brings the crisis card forward, in either language on every page. URGENT = about hurting or
  // killing a person: only the crisis answer shows. ALERT = could also be an everyday question ("emergency contact"):
  // the crisis answer comes first and the other matches stay below it. Whole words where a part would misfire ("pharmacy").
  var URGENT = new RegExp([
    "suicid", "\\bkill(s|ed|ing)? (my|him|her|them|your|one)sel(f|ves)", "\\bkill me\\b", "\\b(hurt|harm|cut)(s|ed|ting|ing)? (my|him|her|them|your|one)sel(f|ves)", "\\bself ?-?(harm|injur|hurt)",
    "want(s)? to die", "wanna die", "better off dead", "dont want to (live|be alive)", "\\bend(ing)? (my|his|her|their) life", "\\bend(ing)? it all", "overdos",
    "\\b(me|se) (quier\\w+ )?mat(o|a|ar)\\b", "matar(me|se|te)", "(quier[oe]|quisiera|ganas de) morir", "morirme", "no quier[oe] vivir", "quitar(me|se|te) la vida", "acabar con (mi|su) vida",
    "hacer(me|se|te) dano", "\\bse (hace|hizo) dano", "lastimar(me|se|te)", "\\b(me|se) (corto|corta|lastimo|lastima)\\b", "cortar(me|se)\\b", "autolesi", "sobredosis"
  ].join("|"));
  var ALERT = /\b(crisis|emergenc(y|ies|ias?)|danger|dangerous|harm|harmed|harming|peligro|911|988)\b/;

  function plain(s) { return String(s).toLowerCase().normalize("NFD").replace(/[\u0300-\u036f]/g, "").replace(/[’']/g, ""); }
  function stem(w) { return w.length > 4 ? w.replace(/(ies)$/, "y").replace(/([^s])s$/, "$1").replace(/^(.{4,})ing$/, "$1") : w; }
  function words(s) { return plain(s).split(/[^a-z0-9]+/).filter(Boolean).map(stem); }
  function hit(list, w) {
    for (var i = 0; i < list.length; i++) if (list[i] === w || (w.length > 2 && list[i].indexOf(w) === 0)) return true;
    return false;
  }
  function score(item, terms, idf) {
    var s = 0;
    terms.forEach(function (t) {
      var best = 0;
      t.forms.forEach(function (f, n) {
        var k = n ? 0.5 : 1, v = (hit(item.qw, f) ? 3 : 0) + (hit(item.aw, f) ? 1 : 0) + (hit(item.tw, f) ? 1 : 0);
        best = Math.max(best, v * k * idf(f));
      });
      s += best;
    });
    return s;
  }
  function find(items, text) {
    var raw = words(text), keep = raw.filter(function (w) { return !STOP[w]; });
    if (!keep.length) return [];
    var terms = keep.map(function (w) {
      var forms = [w];
      SAME.forEach(function (g) { if (g.indexOf(w) > -1) g.forEach(function (x) { if (forms.indexOf(x) < 0) forms.push(x); }); });
      return { forms: forms };
    });
    var seen = {};
    function idf(f) {
      if (seen[f] == null) seen[f] = Math.log(1 + items.length / (1 + items.filter(function (i) { return hit(i.qw, f) || hit(i.aw, f); }).length));
      return seen[f];
    }
    var out = items.map(function (i) { return { i: i, s: score(i, terms, idf) }; }).filter(function (r) { return r.s > 0; })
      .sort(function (a, b) { return b.s - a.s; });
    return out.filter(function (r) { return r.s >= out[0].s * 0.3; }).slice(0, 8).map(function (r) { return r.i; });
  }

  /* ---------- reading the FAQ ---------- */
  // Shows the words (and link) of the part staff edit under that key.
  function copyPart(n, doc) {
    var own = doc.querySelector('[data-ese-edit="' + n.getAttribute("data-hf-from") + '"]');
    if (!own) return;
    n.textContent = own.textContent;
    if (own.getAttribute("href") && n.tagName === "A") n.setAttribute("href", own.getAttribute("href"));
  }
  function read(doc, base) {
    var topics = [];
    [].forEach.call(doc.querySelectorAll("[data-help-topic]"), function (box) {
      var next = (box.getAttribute("data-help-next") || "").split("|"), name = box.getAttribute("data-help-topic");
      function step(p) { return p[1] ? { href: new URL(p[0], base).href, label: p[1] } : null; }
      var t = topics.filter(function (x) { return x.name === name; })[0] || { name: name, group: box.getAttribute("data-help-group") || "", items: [], next: step(next) };
      [].forEach.call(box.tagName === "DETAILS" ? [box] : box.querySelectorAll("details"), function (d) {
        var sum = d.querySelector("summary"), ans = document.createElement("div");
        if (!sum) return;
        [].forEach.call(d.childNodes, function (n) { if (n !== sum) ans.appendChild(document.importNode(n, true)); });
        [].forEach.call(ans.querySelectorAll("[data-hf-from]"), function (n) { copyPart(n, doc); });
        [].forEach.call(ans.querySelectorAll("*"), function (n) {
          ["id", "data-ese-edit", "data-ese-label", "data-ese-kind", "data-hf-from", "class", "style"].forEach(function (a) { n.removeAttribute(a); });
          var h = n.getAttribute("href");
          if (h) n.setAttribute("href", new URL(h, base).href);
        });
        var q = sum.textContent.trim();
        t.items.push({ q: q, a: ans, topic: t, next: d.hasAttribute("data-help-next") ? step(d.getAttribute("data-help-next").split("|")) : t.next, crisis: box.hasAttribute("data-help-crisis") || d.hasAttribute("data-help-crisis"), qw: words(q), aw: words(ans.textContent), tw: words(name + " " + (d.getAttribute("data-help-words") || "")) });
      });
      if (t.items.length && topics.indexOf(t) < 0) topics.push(t);
    });
    return topics;
  }

  function start() {
    var open = document.querySelector(".hf-open"), box = document.getElementById("helpFaq");
    if (!open || !box || !box.showModal || !window.fetch || !window.URL) return;   // the button stays a link to the FAQ
    var body = box.querySelector(".hf-body"), crisis = box.querySelector(".hf-crisis"), src = box.getAttribute("data-src");
    var topics = null, loading = null, input, status, view, opener = open;

    // Parts staff can edit (crisis answer, phones, email) are taken from the page itself, so they can't drift apart.
    [].forEach.call(box.querySelectorAll("[data-hf-from]"), function (n) { copyPart(n, document); });
    linkNumbers(crisis);

    function el(tag, cls, text) { var e = document.createElement(tag); if (cls) e.className = cls; if (text) e.textContent = text; return e; }
    // 911 and 988 in the crisis card become phone links; the words stay the same.
    function linkNumbers(where) {
      var walk = document.createTreeWalker(where, NodeFilter.SHOW_TEXT), list = [], n;
      while ((n = walk.nextNode())) if (!n.parentNode.closest("a")) list.push(n);
      list.forEach(function (t) {
        var parts = t.data.split(/\b(911|988)\b/);
        if (parts.length < 2) return;
        var f = document.createDocumentFragment();
        parts.forEach(function (p, i) { if (i % 2) { var a = el("a", "", p); a.href = "tel:" + p; f.appendChild(a); } else if (p) f.appendChild(document.createTextNode(p)); });
        t.parentNode.replaceChild(f, t);
      });
    }
    function load() {
      if (!src) return Promise.resolve(read(document, location.href));
      return fetch(src).then(function (r) { if (!r.ok) throw new Error(r.status); return r.text().then(function (h) { return read(new DOMParser().parseFromString(h, "text/html"), r.url || new URL(src, location.href).href); }); });
    }
    function show(title, back, fill, focus) {
      view.textContent = "";
      if (back) { var b = el("button", "hf-back", "‹ " + (back.label || T.back)); b.type = "button"; b.addEventListener("click", back.go); view.appendChild(b); }
      var h = el("h3", "", title); h.tabIndex = -1; view.appendChild(h);
      fill();
      if (focus) {
        // Bring what was picked to the top of the panel; after a crisis word the crisis card keeps that place.
        box.scrollTop = back && !crisis.classList.contains("hf-now") ? view.offsetTop - box.querySelector(".hf-top").offsetHeight - 4 : 0;
        h.focus({ preventScroll: true });
      }
    }
    function list(rows) {
      var ul = el("ul", "hf-list");
      rows.forEach(function (r) { var li = el("li"), b = el("button", "", r.label); b.type = "button"; b.addEventListener("click", r.go); li.appendChild(b); ul.appendChild(li); });
      view.appendChild(ul);
    }
    function home(focus) {
      input.value = ""; status.textContent = ""; crisis.classList.remove("hf-now");
      var rows = [], groups = {};
      topics.forEach(function (t) {
        if (!t.group) { rows.push({ label: t.name, go: function () { topic(t, home); } }); return; }
        if (groups[t.group]) { groups[t.group].push(t); return; }
        var g = groups[t.group] = [t];
        rows.push({ label: t.group, go: function () { group(t.group, g); } });
      });
      show(T.pick, null, function () { list(rows); }, focus === true);
    }
    var toHome = function () { home(true); };
    function group(name, g) {
      if (g.length === 1) { topic(g[0], toHome); return; }
      show(name, { label: T.all, go: toHome }, function () { list(g.map(function (t) { return { label: t.name, go: function () { topic(t, function () { group(name, g); }); } }; })); }, true);
    }
    function topic(t, back) {
      var again = function () { topic(t, back); };
      show(t.name, back === home || back === toHome ? { label: T.all, go: toHome } : { go: back }, function () { list(t.items.map(function (i) { return { label: i.q, go: function () { answer(i, again); } }; })); }, true);
    }
    function answer(i, back) {
      show(i.q, { go: back }, function () {
        var a = el("div", "hf-answer"); a.appendChild(i.a.cloneNode(true)); if (i.crisis) linkNumbers(a); view.appendChild(a);
        if (i.next && !i.crisis) { var n = el("a", "hf-next", i.next.label); n.href = i.next.href; view.appendChild(n); }
      }, true);
    }
    function search(focus) {
      var text = input.value, only = URGENT.test(plain(text)), urgent = only || ALERT.test(plain(text));
      crisis.classList.toggle("hf-now", urgent);
      if (urgent) box.scrollTop = 0;
      if (plain(text).trim().length < 2) { var v = text; home(); input.value = v; return; }
      var all = []; topics.forEach(function (t) { all = all.concat(t.items); });
      var got = find(all, text), back = function () { input.value = text; search(true); };
      if (urgent) got = all.filter(function (i) { return i.crisis; }).concat(only ? [] : got.filter(function (i) { return !i.crisis; }));
      // For a crisis word, screen readers hear the crisis card itself.
      status.textContent = urgent ? "" : got.length ? (got.length === 1 ? T.one : got.length + T.many) : T.none;
      said.textContent = urgent ? crisis.textContent.replace(/\s+/g, " ").trim() : "";
      if (!got.length) { if (urgent) view.textContent = ""; else show(T.pick, null, function () { list(topicRows()); }, false); return; }
      show(T.results, { label: T.all, go: toHome }, function () { list(got.map(function (i) { return { label: i.q, go: function () { answer(i, back); } }; })); }, focus === true);
    }
    function topicRows() { return topics.map(function (t) { return { label: t.name, go: function () { topic(t, home); } }; }); }

    var said = el("p"); said.setAttribute("aria-live", "assertive"); said.style.cssText = "position:absolute;width:1px;height:1px;overflow:hidden;clip-path:inset(50%)";
    function build() {
      body.textContent = "";
      var lab = el("label", "", T.search); lab.htmlFor = "hfSearch";
      input = el("input"); input.id = "hfSearch"; input.type = "search"; input.placeholder = T.hint; input.autocomplete = "off"; input.maxLength = 200;
      status = el("p", "hf-status"); status.setAttribute("role", "status");
      view = el("div", "hf-view");
      input.addEventListener("input", function () { search(); });
      input.addEventListener("keydown", function (e) { if (e.key === "Enter") { e.preventDefault(); var b = view.querySelector(".hf-list button"); if (b && input.value.trim()) b.focus(); } });
      [lab, input, status, said, view].forEach(function (n) { body.appendChild(n); });
      home();
    }
    function ready() {
      if (topics) { home(); return; }
      if (loading) return;
      body.textContent = ""; body.appendChild(el("p", "", T.loading));
      loading = load().then(function (t) { if (!t.length) throw new Error("no questions"); topics = t; build(); }).catch(function () {
        body.textContent = ""; body.appendChild(el("p", "", T.fail));
        var a = el("a", "hf-next", T.open); a.href = open.href; body.appendChild(a);
      }).then(function () { loading = null; });
    }
    // The panel starts below the 988 bar and the page header (with its menu button) while they are on the screen.
    // On a very short screen it uses the full height instead: the crisis card is at its top.
    var bars = [document.querySelector(".crisis"), document.querySelector("header.site")];
    function place() {
      var top = 0;
      bars.forEach(function (b) { if (b) { var r = b.getBoundingClientRect(); if (r.height && r.top < innerHeight / 2) top = Math.max(top, r.bottom); } });
      box.style.setProperty("--hf-top", (innerHeight - top < 380 ? 0 : Math.ceil(top)) + "px");
    }
    window.addEventListener("resize", function () { if (box.open) place(); });
    function show_(e) {
      if (e.metaKey || e.ctrlKey || e.shiftKey) return;
      e.preventDefault(); opener = e.currentTarget;
      document.documentElement.classList.add("hf-lock"); place(); box.showModal(); box.scrollTop = 0; ready();
    }
    open.setAttribute("role", "button"); open.setAttribute("aria-haspopup", "dialog");
    open.addEventListener("keydown", function (e) { if (e.key === " ") { e.preventDefault(); open.click(); } });
    open.addEventListener("click", show_);
    [].forEach.call(document.querySelectorAll("[data-help-open]"), function (b) { b.hidden = false; b.addEventListener("click", show_); });
    box.querySelector(".hf-close").addEventListener("click", function () { box.close(); });
    box.addEventListener("click", function (e) {
      var a = e.target.closest("a[href]");
      if (a && !/^tel:|^mailto:/.test(a.getAttribute("href"))) box.close();   // same-page links (#prices) need the panel out of the way
    });
    // A tap outside the panel closes it. On the 988 bar or the page header (menu button) it also does what that link or
    // button says. Listens on the page, because those parts are not covered by the panel's backdrop.
    document.addEventListener("click", function (e) {
      if (!box.open || e.defaultPrevented || e.target !== box && box.contains(e.target) || !e.detail) return;   // defaultPrevented = the click that opened it; detail 0 = keyboard
      var r = box.getBoundingClientRect(), x = e.clientX, y = e.clientY;
      if (x >= r.left && x <= r.right && y >= r.top && y <= r.bottom) return;
      box.close();
      var under = document.elementFromPoint(x, y), act = under && under.closest("a[href],button");
      if (act && bars.some(function (b) { return b && b.contains(act); })) act.click();
    });
    box.addEventListener("close", function () { document.documentElement.classList.remove("hf-lock"); opener.focus({ preventScroll: true }); });
  }
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", start); else start();
})();
