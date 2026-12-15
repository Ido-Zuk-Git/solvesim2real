// solvesim2real home page: the coverage map (one square per case, grouped by benchmark) and the benchmark Ledger.
// The page works without this script (the benchmark table is plain HTML). With it: the map is drawn, the table can be
// sorted and filtered, a benchmark's cases can be shown in place, and cases can be searched across all benchmarks.
// Data: the inline #cov JSON (per benchmark: id, name, count, one state digit per case in registry order, website) and
// data/index.json (benchmarks: [id, name, engine, engine closed, website]; rows: [benchmark index, case id, suite index,
// state index, has own page];
// detail[row]: {fw, strip: [[short, class, agent code, title]], n: [findings, verified, PRs open, PRs merged]}).
// A single-file preview sets window.__SS2R_INDEX__ (the index, inlined) and window.__SS2R_SINGLE__ (links inert).
// There is no page per benchmark: a benchmark opens its own website in a new tab; a case with a run opens its page.
(function () {
  var me = document.currentScript || document.querySelector("script[data-root]");
  var root = (me && me.getAttribute("data-root")) || "";
  var SINGLE = !!window.__SS2R_SINGLE__;
  var STATE_CLASS = ["open", "prog", "verified", "propen", "merged"];
  var cov = JSON.parse(document.getElementById("cov").textContent);
  var byId = {};
  cov.b.forEach(function (b, i) { byId[b[0]] = i; });
  var idx = null, bstart = [], failed = false;
  function $(id) { return document.getElementById(id); }
  function esc(s) { return String(s).replace(/[&<>"']/g, function (c) { return {"&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;"}[c]; }); }
  function slug(s) { return String(s).replace(/[^A-Za-z0-9._-]+/g, "_").replace(/^_+|_+$/g, "") || "_"; }
  function link(h, text) {
    return SINGLE ? '<a data-href="' + esc(h) + '" title="Not part of this preview">' + text + "</a>" : '<a href="' + esc(h) + '">' + text + "</a>";
  }
  function href(r) {
    return r[4] ? root + "sim/" + idx.benchmarks[r[0]][0] + "/" + slug(r[1]) + ".html" : "";
  }
  function loaded(d) {
    idx = d;
    for (var i = 0; i < d.rows.length; i++) if (bstart[d.rows[i][0]] === undefined) bstart[d.rows[i][0]] = i;
    document.querySelectorAll("button.exp").forEach(function (b) { b.hidden = false; });
    apply();
  }
  function noIndex() { failed = true; apply(); }

  // ---------------------------------------------------------------- coverage map
  // squares: 7 px on a wide screen; 5 px on a phone, so that the map stays short there and each square still reads
  var CELL = 7, GAP = 2, PITCH = 9, tip = $("tip");
  function sizes() { var small = window.innerWidth < 560; CELL = small ? 5 : 7; GAP = small ? 1 : 2; PITCH = CELL + GAP; }
  function colors() {
    var cs = getComputedStyle(document.documentElement), out = [];
    for (var i = 0; i < 5; i++) out.push(cs.getPropertyValue("--s" + i).trim() || "#999");
    return out;
  }
  function draw(box) {
    var bi = +box.getAttribute("data-b"), b = cov.b[bi], n = b[2], s = b[3];
    var w = Math.max(PITCH, box.clientWidth), cols = Math.max(1, Math.floor((w + GAP) / PITCH)), rows = Math.ceil(n / cols);
    var cv = box.querySelector("canvas"), fresh = !cv, dpr = Math.max(1, window.devicePixelRatio || 1);
    if (fresh) cv = document.createElement("canvas");
    var cw = Math.min(n, cols) * PITCH - GAP, ch = Math.max(1, rows * PITCH - GAP);
    cv.width = Math.round(cw * dpr); cv.height = Math.round(ch * dpr);
    cv.style.width = cw + "px"; cv.style.height = ch + "px";
    cv.setAttribute("role", "img");
    cv.setAttribute("aria-label", b[1] + ": " + n + " cases");
    var ctx = cv.getContext("2d"), col = colors();
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    ctx.clearRect(0, 0, cw, ch);
    for (var k = 0; k < n; k++) {
      ctx.fillStyle = col[+s.charAt(k)];
      ctx.fillRect((k % cols) * PITCH, Math.floor(k / cols) * PITCH, CELL, CELL);
    }
    cv._cols = cols; cv._bi = bi;
    if (fresh) {
      box.innerHTML = ""; box.appendChild(cv);
      cv.addEventListener("mousemove", hover); cv.addEventListener("mouseleave", function () { tip.style.display = "none"; });
      cv.addEventListener("click", go);
    }
  }
  function at(ev) {
    var cv = ev.currentTarget, r = cv.getBoundingClientRect();
    var c = Math.floor((ev.clientX - r.left) / PITCH), rr = Math.floor((ev.clientY - r.top) / PITCH);
    var k = rr * cv._cols + c, b = cov.b[cv._bi];
    return (c >= 0 && c < cv._cols && k >= 0 && k < b[2]) ? {bi: cv._bi, k: k} : null;
  }
  function hover(ev) {
    var h = at(ev);
    if (!h) { tip.style.display = "none"; return; }
    var b = cov.b[h.bi], st = cov.states[+b[3].charAt(h.k)];
    var name = idx ? idx.rows[bstart[h.bi] + h.k][1] : "case " + (h.k + 1);
    tip.textContent = b[1] + " · " + name + " · " + st;
    tip.style.display = "block";
    tip.style.left = Math.max(4, Math.min(ev.clientX + 12, window.innerWidth - tip.offsetWidth - 8)) + "px";
    tip.style.top = (ev.clientY + 14) + "px";
  }
  function go(ev) {
    var h = at(ev);
    if (!h) return;
    var own = idx ? href(idx.rows[bstart[h.bi] + h.k]) : "";
    if (own) { if (!SINGLE) location.href = own; }
    else if (cov.b[h.bi][4]) window.open(cov.b[h.bi][4], "_blank", "noopener");
  }
  var boxes = Array.prototype.slice.call(document.querySelectorAll(".cells[data-b]"));
  function drawAll() { sizes(); boxes.forEach(function (bx) { if (!bx.hasAttribute("data-large")) draw(bx); }); }
  document.querySelectorAll("button[data-expand]").forEach(function (btn) {
    btn.addEventListener("click", function () { var bx = btn.closest(".cells"); bx.removeAttribute("data-large"); draw(bx); });
  });
  drawAll();
  var rt = null, lastW = window.innerWidth;
  window.addEventListener("resize", function () {
    clearTimeout(rt);
    rt = setTimeout(function () { if (window.innerWidth !== lastW) { lastW = window.innerWidth; drawAll(); } }, 150);
  });
  if (window.matchMedia) {
    var mq = window.matchMedia("(prefers-color-scheme: dark)");
    if (mq.addEventListener) mq.addEventListener("change", drawAll);
  }

  // ---------------------------------------------------------------- benchmark Ledger
  var q = $("q"), ff = $("ff"), sortSel = $("sort"), tbody = document.querySelector("#bt tbody");
  var brows = Array.prototype.slice.call(tbody.querySelectorAll("tr[data-b]"));
  var btext = {};
  brows.forEach(function (tr) { btext[tr.getAttribute("data-b")] = tr.getAttribute("data-s"); });
  var casesBox = $("cases"), crows = $("rows"), more = $("more"), ccount = $("ccount"), shown = 100;
  var LEDGER_HEAD = document.querySelector("#cases thead").outerHTML;
  function state() { var r = document.querySelector('input[name="fs"]:checked'); return r ? r.value : ""; }
  function strip(d) {
    if (!d) return '<div class="phs zero" aria-label="Not started"></div><span class="fw none">not started</span>';
    var cells = d.strip.map(function (p) { return '<li class="' + p[1] + '" title="' + esc(p[3]) + '"><i>' + esc(p[0]) + "</i><b>" + esc(p[2]) + "</b></li>"; }).join("");
    var fw = d.fw != null && idx.frameworks[d.fw] ? idx.frameworks[d.fw][1] : "";
    return '<ol class="phs" aria-label="Phases">' + cells + '</ol><span class="fw">' + esc(fw) + "</span>";
  }
  function caseRow(i) {
    var r = idx.rows[i], bm = idx.benchmarks[r[0]], d = idx.detail[i], nn = d ? d.n : null, su = idx.suites[r[2]];
    var h = href(r);
    return '<tr><td class="c-scene"><span class="scene">' + (h ? link(h, esc(r[1])) : esc(r[1])) + '</span><span class="sub">' +
      esc(bm[1]) + (su ? " · " + esc(su) : "") + "</span></td>" +
      '<td class="c-sim mono">' + esc(bm[2]) + (bm[3] ? ' <span class="tag closed">engine closed</span>' : "") + "</td>" +
      '<td class="c-ph">' + strip(d) + "</td>" +
      '<td class="n" data-l="Findings">' + (nn ? nn[0] : "–") + '</td><td class="n" data-l="Verified">' + (nn ? nn[1] : "–") +
      '</td><td class="n" data-l="PRs open/merged">' + (nn ? nn[2] + " / " + nn[3] : "–") + "</td>" +
      '<td class="c-st"><span class="st ' + STATE_CLASS[r[3]] + '">' + esc(idx.states[r[3]]) + "</span></td></tr>";
  }
  function apply() {
    var t = (q.value || "").trim().toLowerCase(), s = state(), si = cov.states.indexOf(s), fi = -1;
    if (ff.value && idx) idx.frameworks.forEach(function (f, i) { if (f[0] === ff.value) fi = i; });
    var filtering = !!(t || s || ff.value), count = {}, hits = [];
    if (idx && filtering) {
      for (var i = 0; i < idx.rows.length; i++) {
        var r = idx.rows[i], id = idx.benchmarks[r[0]][0];
        if (si >= 0 && r[3] !== si) continue;
        if (fi >= 0 && (!idx.detail[i] || idx.detail[i].fw !== fi)) continue;
        var own = !t || (r[1] + " " + idx.suites[r[2]]).toLowerCase().indexOf(t) >= 0;
        if (own || btext[id].indexOf(t) >= 0) count[id] = (count[id] || 0) + 1;
        if (own && (t || si >= 0 || fi >= 0)) hits.push(i);
      }
    }
    var visible = 0;
    brows.forEach(function (tr) {
      var id = tr.getAttribute("data-b"), ok = true;
      if (filtering) {
        if (idx) ok = !!count[id];
        else ok = (!t || btext[id].indexOf(t) >= 0) && (si < 0 || cov.b[byId[id]][3].indexOf(String(si)) >= 0);
      }
      tr.hidden = !ok;
      var x = tr.nextElementSibling;
      if (x && x.classList.contains("bx")) x.hidden = !ok;
      if (ok) visible++;
    });
    $("nob").hidden = visible > 0;
    // matching cases across all benchmarks: shown for a case search, a state or a framework
    var want = (si >= 0 || fi >= 0 || (!!t && (!idx || hits.length > 0))) && !(failed && !t && si < 0);
    casesBox.hidden = !want;
    if (!want) return;
    if (!idx) {
      crows.innerHTML = '<tr><td colspan="7">' + (failed ? "Searching individual cases needs the site's index, which is not available here." : "Loading the index…") + "</td></tr>";
      more.innerHTML = ""; ccount.textContent = ""; return;
    }
    var out = [];
    for (var j = 0; j < hits.length && j < shown; j++) out.push(caseRow(hits[j]));
    crows.innerHTML = out.join("") || '<tr><td colspan="7">No case matches.</td></tr>';
    ccount.textContent = hits.length.toLocaleString() + " cases";
    more.innerHTML = hits.length > shown ? '<button type="button" class="btn">Show 100 more (' + shown + " of " + hits.length.toLocaleString() + ")</button>" : "";
    var bt = more.querySelector("button");
    if (bt) bt.onclick = function () { shown += 100; apply(); };
  }
  function sortRows() {
    var k = sortSel.value;
    function key(tr) {
      var y = -+tr.getAttribute("data-year"), n = -+tr.getAttribute("data-n"), p = -+tr.getAttribute("data-p"), nm = tr.getAttribute("data-name");
      return k === "n" ? [n, nm] : k === "p" ? [p, y, nm] : k === "name" ? [nm] : [y, nm];
    }
    brows.sort(function (a, b) {
      var x = key(a), y = key(b);
      for (var i = 0; i < x.length; i++) if (x[i] !== y[i]) return x[i] < y[i] ? -1 : 1;
      return 0;
    });
    brows.forEach(function (tr) {
      var x = tr.nextElementSibling;
      tbody.appendChild(tr);
      if (x && x.classList.contains("bx")) tbody.appendChild(x);
    });
  }
  // a benchmark's cases in place: the cases with progress first, then the first open ones
  tbody.addEventListener("click", function (ev) {
    var btn = ev.target.closest("button.exp");
    if (!btn || !idx) return;
    var tr = btn.closest("tr"), x = tr.nextElementSibling;
    if (x && x.classList.contains("bx")) {
      x.remove(); btn.setAttribute("aria-expanded", "false"); btn.textContent = "show cases"; return;
    }
    var id = tr.getAttribute("data-b"), bi = byId[id], b = cov.b[bi], start = bstart[bi], n = b[2], pick = [], k;
    for (k = 0; k < n; k++) if (idx.rows[start + k][3] > 0) pick.push(start + k);
    for (k = 0; k < n && pick.length < 25; k++) if (idx.rows[start + k][3] === 0) pick.push(start + k);
    var row = document.createElement("tr");
    row.className = "bx";
    row.innerHTML = '<td colspan="' + tr.cells.length + '"><div class="bxi"><table class="ledger">' + LEDGER_HEAD + "<tbody>" + pick.map(caseRow).join("") +
      '</tbody></table>' + (n > pick.length ? '<p class="sub">Showing ' + pick.length + " of " + n.toLocaleString() +
      " cases, those with progress first; search for a case id to find any other.</p>" : "") + "</div></td>";
    tr.parentNode.insertBefore(row, tr.nextSibling);
    btn.setAttribute("aria-expanded", "true"); btn.textContent = "hide cases";
  });
  [q, ff].forEach(function (el) { el.addEventListener("input", function () { shown = 100; apply(); }); });
  document.querySelectorAll('input[name="fs"]').forEach(function (el) { el.addEventListener("change", function () { shown = 100; apply(); }); });
  sortSel.addEventListener("change", sortRows);
  document.addEventListener("click", function (e) { if (e.target.closest && e.target.closest("a[data-href]")) e.preventDefault(); });

  if (window.__SS2R_INDEX__) loaded(window.__SS2R_INDEX__);
  else if (window.fetch && location.protocol !== "file:") {
    fetch(root + "data/index.json").then(function (r) { if (!r.ok) throw r; return r.json(); }).then(loaded, noIndex);
  } else noIndex();
})();
