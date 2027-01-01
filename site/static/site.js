(() => {
  const reduced = matchMedia("(prefers-reduced-motion: reduce)");
  const motion = new Map();
  const timing = { duration: 230, easing: "cubic-bezier(.2,.7,.2,1)" };

  function animate(element, frames, complete) {
    const previous = motion.get(element);
    if (previous) previous.cancel();
    motion.delete(element);
    if (reduced.matches || !element.animate) {
      if (complete) complete();
      return;
    }
    const animation = element.animate(frames, timing);
    motion.set(element, animation);
    animation.onfinish = () => {
      if (motion.get(element) !== animation) return;
      motion.delete(element);
      if (complete) complete();
    };
  }
  reduced.addEventListener("change", () => {
    if (reduced.matches) for (const animation of motion) animation.finish();
  });

  function fold(element, from, opening, complete) {
    const height = opening ? element.firstElementChild.getBoundingClientRect().height : 0;
    animate(
      element,
      [
        { height: from + "px", overflow: "hidden" },
        { height: height + "px", overflow: "hidden" },
      ],
      complete,
    );
  }

  document.querySelectorAll("details").forEach((details) => {
    const summary = details.querySelector("summary");
    const foldBody = document.createElement("div");
    const inner = document.createElement("div");
    inner.className = "fold-inner";
    while (summary.nextSibling) inner.appendChild(summary.nextSibling);
    foldBody.appendChild(inner);
    details.appendChild(foldBody);
    let closing = false;
    summary.addEventListener("click", (event) => {
      if (reduced.matches && !motion.has(foldBody)) return;
      event.preventDefault();
      const opening = !details.open || closing;
      const height = details.open ? foldBody.getBoundingClientRect().height : 0;
      details.open = true;
      closing = !opening;
      fold(foldBody, height, opening, () => {
        details.open = opening;
        closing = false;
      });
    });
  });

  if ("IntersectionObserver" in window) {
    const entrances = new IntersectionObserver((entries) => {
      entries.forEach((entry) => {
        if (!entry.isIntersecting) return;
        if (!reduced.matches) entry.target.classList.add("arrive");
        entrances.unobserve(entry.target);
      });
    });
    document.querySelectorAll(".hl, .method, .sec-head, .prompt, .page > *").forEach((el) => {
      entrances.observe(el);
    });
  }

  // Fit sandboxed explanation frames to their content, and refit when <details> inside them expand or collapse.
  const explObservers = new WeakMap();
  const explDocs = new WeakSet();
  function fitExpl(frame) {
    if (frame.closest("[hidden]")) return;
    try {
      const doc = frame.contentDocument;
      const rootEl = doc?.documentElement;
      if (!rootEl) return;
      const body = doc.body;
      const height = Math.max(Math.ceil(rootEl.getBoundingClientRect().height), body ? body.scrollHeight : 0);
      if (height > 0) frame.style.height = height + 24 + "px";
    } catch (_error) {}
  }
  function bindExpl(frame) {
    try {
      const doc = frame.contentDocument;
      const rootEl = doc?.documentElement;
      if (!doc || !rootEl) return;
      if (!explDocs.has(doc)) {
        explDocs.add(doc);
        const prev = explObservers.get(frame);
        if (prev) prev.disconnect();
        if ("ResizeObserver" in window) {
          const ro = new ResizeObserver(() => fitExpl(frame));
          ro.observe(rootEl);
          explObservers.set(frame, ro);
        } else {
          doc.addEventListener("toggle", () => fitExpl(frame), true);
        }
      }
      fitExpl(frame);
    } catch (_error) {}
  }
  const explFrames = Array.from(document.querySelectorAll("iframe.expl"));
  if (explFrames.length) {
    explFrames.forEach((frame) => {
      frame.addEventListener("load", () => bindExpl(frame));
      if (frame.contentDocument?.readyState === "complete") bindExpl(frame);
    });
    window.addEventListener("load", () => {
      explFrames.forEach(bindExpl);
    });
    window.addEventListener("resize", () => {
      explFrames.forEach(fitExpl);
    });
  }

  // Switch between multiple visual findings on a simulation page without losing plain-link fallback.
  document.querySelectorAll(".fswitch").forEach((nav) => {
    const section = nav.closest(".visuals");
    if (!section) return;
    const tabs = Array.from(nav.querySelectorAll("a[data-fpanel]"));
    const panels = Array.from(section.querySelectorAll(".fpanel[data-fpanel]"));
    function selectTab(tab, updateHash) {
      const id = tab.getAttribute("data-fpanel");
      tabs.forEach((t) => {
        if (t === tab) t.setAttribute("aria-current", "true");
        else t.removeAttribute("aria-current");
      });
      panels.forEach((panel) => {
        const active = panel.getAttribute("data-fpanel") === id;
        if (!active) {
          panel.querySelectorAll("video").forEach((v) => {
            v.pause();
          });
        }
        panel.hidden = !active;
        if (active) {
          panel.querySelectorAll("iframe.expl").forEach((frame) => {
            bindExpl(frame);
            fitExpl(frame);
          });
        }
      });
      const fid = tab.getAttribute("data-fid");
      if (updateHash && fid && history.replaceState) {
        try {
          history.replaceState(null, "", "#f-" + encodeURIComponent(fid));
        } catch (_error) {}
      }
    }
    nav.addEventListener("click", (event) => {
      if (event.metaKey || event.ctrlKey || event.shiftKey || event.altKey || event.button !== 0) return;
      const tab = event.target.closest("a[data-fpanel]");
      if (!tab) return;
      event.preventDefault();
      selectTab(tab, true);
    });
    if (location.hash.startsWith("#f-")) {
      const wanted = decodeURIComponent(location.hash.slice(3));
      const match = tabs.find((t) => t.getAttribute("data-fid") === wanted);
      if (match) selectTab(match, false);
    }
  });

  if (!document.getElementById("bt")) return;
  const current = document.querySelector(".top [aria-current]");
  const contribute = document.querySelector('.top a[href$="#correct"]');
  if (current && contribute && "IntersectionObserver" in window) {
    new IntersectionObserver(([entry]) => {
      if (entry.isIntersecting) {
        current.removeAttribute("aria-current");
        contribute.setAttribute("aria-current", "location");
      } else {
        contribute.removeAttribute("aria-current");
        current.setAttribute("aria-current", "page");
      }
    }).observe(document.getElementById("correct"));
  }
  var me = document.currentScript || document.querySelector("script[data-root]");
  var root = me?.getAttribute("data-root") || "";
  var SINGLE = !!window.__SS2R_SINGLE__;
  var STATE_CLASS = ["open", "prog", "propen", "merged"]; // build.STATES: not started, work started, PR sent, PR merged
  var byId = {}; // benchmark id -> its index in data/index.json
  document.querySelectorAll("#bt tr[data-b]").forEach((tr) => {
    byId[tr.getAttribute("data-b")] = +tr.getAttribute("data-i");
  });
  var STATES = Array.prototype.map.call(document.querySelectorAll('input[name="fs"]'), (el) => el.value).filter(Boolean);
  var idx = null,
    bstart = [],
    failed = false;
  function $(id) {
    return document.getElementById(id);
  }
  function esc(s) {
    return String(s).replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[c]);
  }
  function slug(s) {
    return (
      String(s)
        .replace(/[^A-Za-z0-9._-]+/g, "_")
        .replace(/^_+|_+$/g, "") || "_"
    );
  }
  function link(h, text) {
    return SINGLE
      ? '<a data-href="' + esc(h) + '" title="Not part of this preview">' + text + "</a>"
      : '<a href="' + esc(h) + '">' + text + "</a>";
  }
  function href(r) {
    return r[4] ? root + "sim/" + idx.benchmarks[r[0]][0] + "/" + slug(r[1]) + ".html" : "";
  }
  function loaded(d) {
    idx = d;
    for (var i = 0; i < d.rows.length; i++) if (bstart[d.rows[i][0]] === undefined) bstart[d.rows[i][0]] = i;
    document.querySelectorAll("button.exp").forEach((b) => {
      b.hidden = false;
    });
    apply();
  }
  function noIndex() {
    failed = true;
    apply();
  }

  // Filters use the case index embedded at build time.
  var q = $("q"),
    ff = $("ff"),
    sortSel = $("sort"),
    tbody = document.querySelector("#bt tbody");
  var brows = Array.prototype.slice.call(tbody.querySelectorAll("tr[data-b]"));
  var btext = {};
  brows.forEach((tr) => {
    btext[tr.getAttribute("data-b")] = tr.getAttribute("data-s");
  });
  var casesBox = $("cases"),
    crows = $("rows"),
    more = $("more"),
    ccount = $("ccount"),
    shown = 100;
  var LEDGER_HEAD = document.querySelector("#cases thead").outerHTML;
  function state() {
    var r = document.querySelector('input[name="fs"]:checked');
    return r ? r.value : "";
  }
  function strip(d, c) {
    if (!d && c)
      return (
        '<div class="phs zero" aria-label="Claimed"></div><span class="fw">claimed by ' +
        c.map((x) => link(x[1], "@" + esc(x[0]))).join(", ") +
        "</span>"
      );
    if (!d) return '<div class="phs zero" aria-label="Not started"></div><span class="fw none">not started</span>';
    var cells = d.strip
      .map((p) => '<li class="' + p[1] + '" title="' + esc(p[3]) + '"><i>' + esc(p[0]) + "</i><b>" + esc(p[2]) + "</b></li>")
      .join("");
    var fw = d.fw != null && idx.frameworks[d.fw] ? idx.frameworks[d.fw][1] : "";
    return '<ol class="phs" aria-label="Phases">' + cells + '</ol><span class="fw">' + esc(fw) + "</span>";
  }
  function caseRow(i) {
    var r = idx.rows[i],
      bm = idx.benchmarks[r[0]],
      d = idx.detail[i],
      nn = d ? d.n : null,
      su = idx.suites[r[2]];
    var h = href(r);
    return (
      "<tr" +
      (d ? ' class="go"' : "") +
      '><td class="c-scene"><span class="scene">' +
      (h ? link(h, esc(r[1])) : esc(r[1])) +
      '</span><span class="sub">' +
      '<span class="bm">' +
      esc(bm[1]) +
      (su ? " · " : "") +
      "</span>" +
      esc(su || "") +
      "</span></td>" +
      '<td class="c-sim mono">' +
      esc(bm[2]) +
      (bm[3] ? ' <span class="tag closed">engine closed</span>' : "") +
      "</td>" +
      '<td class="c-ph">' +
      strip(d, idx.claims?.[i]) +
      "</td>" +
      '<td class="n" data-l="Findings">' +
      (nn ? nn[0] : "–") +
      '</td><td class="n" data-l="Verified">' +
      (nn ? nn[1] : "–") +
      '</td><td class="n" data-l="PRs sent/merged">' +
      (nn ? nn[2] + " / " + nn[3] : "–") +
      "</td>" +
      '<td class="c-st"><span class="st ' +
      STATE_CLASS[r[3]] +
      '">' +
      esc(idx.states[r[3]]) +
      "</span></td></tr>"
    );
  }
  function apply() {
    var t = (q.value || "").trim().toLowerCase(),
      s = state(),
      si = STATES.indexOf(s),
      fi = -1;
    if (ff.value && idx)
      idx.frameworks.forEach((f, i) => {
        if (f[0] === ff.value) fi = i;
      });
    var filtering = !!(t || s || ff.value),
      count = {},
      hits = [];
    if (idx && filtering) {
      for (var i = 0; i < idx.rows.length; i++) {
        var r = idx.rows[i],
          id = idx.benchmarks[r[0]][0];
        if (si >= 0 && r[3] !== si) continue;
        if (fi >= 0 && (!idx.detail[i] || idx.detail[i].fw !== fi)) continue;
        var own = !t || (r[1] + " " + idx.suites[r[2]]).toLowerCase().indexOf(t) >= 0;
        if (own || btext[id].indexOf(t) >= 0) count[id] = (count[id] || 0) + 1;
        if (own && (t || si >= 0 || fi >= 0)) hits.push(i);
      }
    }
    var visible = 0;
    brows.forEach((tr) => {
      var id = tr.getAttribute("data-b"),
        ok = true;
      if (filtering) {
        if (idx) ok = !!count[id];
        else ok = (!t || btext[id].indexOf(t) >= 0) && (si < 0 || +tr.getAttribute("data-c").split(",")[si] > 0);
      }
      tr.hidden = !ok;
      var x = tr.nextElementSibling;
      if (x?.classList.contains("bx")) x.hidden = !ok;
      if (ok) visible++;
    });
    $("nob").hidden = visible > 0;
    if (openRow?.hidden) closePanel();
    // matching cases across all benchmarks: shown for a case search, a state or a framework
    var want = (si >= 0 || fi >= 0 || (!!t && (!idx || hits.length > 0))) && !(failed && !t && si < 0);
    casesBox.hidden = !want;
    if (!want) return;
    if (!idx) {
      crows.innerHTML =
        '<tr><td colspan="7">' +
        (failed ? "Searching individual cases needs the site's index, which is not available here." : "Loading the index…") +
        "</td></tr>";
      more.innerHTML = "";
      ccount.textContent = "";
      return;
    }
    var out = [];
    for (var j = 0; j < hits.length && j < shown; j++) out.push(caseRow(hits[j]));
    crows.innerHTML = out.join("") || '<tr><td colspan="7">No case matches.</td></tr>';
    ccount.textContent = hits.length.toLocaleString() + " cases";
    more.innerHTML =
      hits.length > shown
        ? '<button type="button" class="btn">Show 100 more (' + shown + " of " + hits.length.toLocaleString() + ")</button>"
        : "";
    var bt = more.querySelector("button");
    if (bt)
      bt.onclick = () => {
        shown += 100;
        apply();
      };
  }
  function sortRows() {
    var k = sortSel.value;
    function key(tr) {
      var y = -+tr.getAttribute("data-year"),
        n = -+tr.getAttribute("data-n"),
        p = -+tr.getAttribute("data-p"),
        nm = tr.getAttribute("data-name");
      return k === "n" ? [n, nm] : k === "p" ? [p, y, nm] : k === "name" ? [nm] : [y, nm];
    }
    brows.sort((a, b) => {
      var x = key(a),
        y = key(b);
      for (var i = 0; i < x.length; i++) if (x[i] !== y[i]) return x[i] < y[i] ? -1 : 1;
      return 0;
    });
    brows.forEach((tr) => {
      var x = tr.nextElementSibling;
      tbody.appendChild(tr);
      if (x?.classList.contains("bx")) tbody.appendChild(x);
    });
  }
  // On a phone the benchmarks are a row of cards (style.css), so one benchmark's cases open below the row, a few at first.
  const phone = matchMedia("(max-width: 760px)"),
    cards = tbody.closest(".tw"),
    panel = $("bcases"),
    FEW = 6;
  var openRow = null;
  function expanded(btn, on) {
    btn.setAttribute("aria-expanded", String(on));
    btn.textContent = on ? "hide cases" : "show cases";
  }
  function closePanel() {
    if (openRow) expanded(openRow.querySelector("button.exp"), false);
    openRow = null;
    panel.hidden = true;
    panel.innerHTML = "";
  }
  function openPanel(tr) {
    const { pick, n } = casesOf(tr);
    closePanel();
    openRow = tr;
    expanded(tr.querySelector("button.exp"), true);
    panel.innerHTML =
      "<h3>" +
      esc(idx.benchmarks[byId[tr.getAttribute("data-b")]][1]) +
      '</h3><div class="tw"><table class="ledger">' +
      LEDGER_HEAD +
      "<tbody>" +
      pick.map(caseRow).join("") +
      "</tbody></table></div>" +
      (pick.length > FEW ? '<button type="button" class="btn">Show ' + (pick.length - FEW) + " more</button>" : "") +
      (n > pick.length
        ? '<p class="sub note">' + n.toLocaleString() + " cases in all; search for a case id to find any other.</p>"
        : "");
    const rest = Array.from(panel.querySelectorAll("tbody tr")).slice(FEW),
      all = panel.querySelector(".btn");
    rest.forEach((row) => {
      row.hidden = true;
    });
    if (all)
      all.onclick = () => {
        rest.forEach((row) => {
          row.hidden = false;
        });
        all.remove();
      };
    panel.hidden = false;
    animate(panel, [{ opacity: 0.3 }, { opacity: 1 }]);
  }
  var wasPhone = phone.matches;
  phone.addEventListener("change", () => {
    // the two layouts open cases in different places
    if (phone.matches === wasPhone) return;
    wasPhone = phone.matches;
    closePanel();
    tbody.querySelectorAll("tr.bx").forEach((x) => {
      expanded(x.previousElementSibling.querySelector("button.exp"), false);
      x.remove();
    });
  });

  // a benchmark's cases: those with progress first, then the first open ones
  function casesOf(tr) {
    var start = bstart[byId[tr.getAttribute("data-b")]],
      n = +tr.getAttribute("data-n"),
      pick = [],
      k;
    for (k = 0; k < n; k++) if (idx.rows[start + k][3] > 0) pick.push(start + k);
    for (k = 0; k < n && pick.length < 25; k++) if (idx.rows[start + k][3] === 0) pick.push(start + k);
    return { pick, n };
  }
  tbody.addEventListener("click", (ev) => {
    var btn = ev.target.closest("button.exp");
    if (!btn || !idx) return;
    var tr = btn.closest("tr"),
      x = tr.nextElementSibling;
    if (phone.matches) return tr === openRow ? closePanel() : openPanel(tr);
    if (x?.classList.contains("bx")) {
      const opening = btn.getAttribute("aria-expanded") === "false";
      const body = x.querySelector(".case-fold");
      expanded(btn, opening);
      fold(body, body.getBoundingClientRect().height, opening, () => {
        if (!opening) x.remove();
      });
      return;
    }
    const { pick, n } = casesOf(tr);
    var row = document.createElement("tr");
    row.className = "bx";
    row.innerHTML =
      '<td colspan="' +
      tr.cells.length +
      '"><div class="case-fold"><div class="bxi"><div class="tw"><table class="ledger">' +
      LEDGER_HEAD +
      "<tbody>" +
      pick.map(caseRow).join("") +
      "</tbody></table></div>" +
      (n > pick.length
        ? '<p class="sub">Showing ' +
          pick.length +
          " of " +
          n.toLocaleString() +
          " cases, those with progress first; search for a case id to find any other.</p>"
        : "") +
      "</div></div></td>";
    tr.parentNode.insertBefore(row, tr.nextSibling);
    fold(row.querySelector(".case-fold"), 0, true);
    expanded(btn, true);
  });
  function refresh() {
    shown = 100;
    apply();
    cards.scrollLeft = 0;
    animate(tbody, [{ opacity: 0.72 }, { opacity: 1 }]);
    if (!casesBox.hidden) animate(crows, [{ opacity: 0.72 }, { opacity: 1 }]);
  }
  q.addEventListener("input", refresh);
  ff.addEventListener("change", refresh);
  document.querySelectorAll('input[name="fs"]').forEach((el) => {
    el.addEventListener("change", refresh);
  });
  sortSel.addEventListener("change", () => {
    sortRows();
    cards.scrollLeft = 0;
    animate(tbody, [{ opacity: 0.72 }, { opacity: 1 }]);
  });
  document.addEventListener("click", (e) => {
    if (e.target.closest?.("a[data-href]")) e.preventDefault();
  });

  try {
    loaded(JSON.parse($("case-index").textContent));
  } catch (_error) {
    noIndex();
  }
})();
