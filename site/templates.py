"""All HTML of the website (theme "Ledger": tracker first, with the coverage map at the top of the home page).
build.py turns the registry into plain dicts ("views") and calls these functions; nothing here reads files.  To change
the design, replace this module and static/style.css; the view dicts are the interface (documented on each function).
"""
from __future__ import annotations

import json
from html import escape

SITE_NAME = "solvesim2real"
STATE_CLASS = {"open": "open", "in progress": "prog", "finding verified": "verified", "PR open": "propen",
               "PR merged": "merged"}
_BUILT = {"stamp": "", "repo": ""}
CLOSED_TAG = ' <span class="tag closed" title="closed physics engine: corrections can only go to the benchmark\'s own code">engine closed</span>'


def set_built(stamp: str, repo: str) -> None:
    _BUILT.update(stamp=stamp, repo=repo)


def e(x) -> str:
    return escape("" if x is None else str(x), quote=True)


def page(title: str, body: str, root: str, active: str = "", scripts: str = "") -> str:
    """root: relative path from this page to the site root ('' or '../' ...)."""
    nav = "".join(f'<a href="{root}{h}"{" aria-current=page" if k == active else ""}>{lbl}</a>' for k, h, lbl in (
        ("sims", "index.html", "Coverage"), ("frameworks", "frameworks/index.html", "Frameworks")))
    nav += f'<a href="{e(_BUILT["repo"])}">GitHub</a>'
    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>{e(title)} · {SITE_NAME}</title><link rel="stylesheet" href="{root}static/style.css"></head>
<body><header class="top"><div class="wrap"><a class="brand" href="{root}index.html">solve<span>sim2real</span></a>
<nav aria-label="Main">{nav}</nav></div></header>
<main>{body}</main>
{scripts}
</body></html>
"""


def state_badge(state: str) -> str:
    return f'<span class="st {STATE_CLASS.get(state, "open")}">{e(state)}</span>'


def phase_strip(strip: list[dict] | None, fw_name: str | None = None) -> str:
    """strip: [{short, title, cls ('d' done, 'h' human done, 'r' running, 'w' waiting, 'f' failed, '' none), code}]"""
    if not strip:
        return '<div class="phs zero" aria-label="Not started"></div><span class="fw none">not started</span>'
    cells = "".join(f'<li class="{e(p["cls"])}" title="{e(p["title"])}"><i>{e(p["short"])}</i><b>{e(p["code"])}</b></li>'
                    for p in strip)
    return f'<ol class="phs" aria-label="Phases">{cells}</ol><span class="fw">{e(fw_name or "")}</span>'


def engine_tags(b: dict) -> str:
    return CLOSED_TAG if b.get("engine_closed") else ""


LEDGER_HEAD = ('<thead><tr><th>Simulation</th><th>Engine</th><th>Phases · agent per phase · framework</th>'
               '<th class="n" title="Findings">Find.</th><th class="n" title="Findings verified by a human">Ver.</th>'
               '<th class="n" title="Upstream PRs open / merged">PRs</th><th>State</th></tr></thead>')


def legend(fw_legend: str) -> str:
    return (f'<div class="legend"><span><i class="sw d"></i>done</span><span><i class="sw h"></i>human verification</span>'
            f'<span><i class="sw r"></i>running</span><span><i class="sw"></i>not reached</span><span>{e(fw_legend)}</span>'
            '<span>cc Claude Code · cx Codex · hu human</span></div>')


SAT_LABEL = {"not_saturated": "not saturated", "saturated": "saturated", "borderline": "borderline",
             "no_standard_score": "training suite, no standard score", "unknown": "no recent score found"}


def sat_short(sat: dict | None, link=True) -> str:
    """The compact saturation cell: status, and the best reported score as a tooltip with its source link."""
    if not sat:
        return '<span class="sub">–</span>'
    lbl = SAT_LABEL.get(sat.get("status"), sat.get("status") or "–")
    cls = {"not_saturated": "ok", "borderline": "bd", "saturated": "bd"}.get(sat.get("status"), "na")
    best = sat.get("best_reported") or ""
    txt = f'<span class="sat {cls}" title="{e(best)}">{e(lbl)}</span>'
    if link and sat.get("source") and str(sat["source"]).startswith("http"):
        txt += f' <a class="src" href="{e(sat["source"])}" title="Source of the best reported score">source</a>'
    return txt


def plural(n: int, word: str) -> str:
    return f"{n:,} {word}{'' if n == 1 else 's'}"


def bar(counts: list[int], states: list[str]) -> str:
    tot = max(1, sum(counts))
    return '<span class="sbar" aria-hidden="true">' + "".join(
        f'<i style="width:{100 * c / tot:.3f}%;background:var(--s{i})" title="{e(states[i])}: {c:,}"></i>'
        for i, c in enumerate(counts) if c) + "</span>"


def progress_text(counts: list[int], states: list[str]) -> str:
    started = sum(counts[1:])
    if not started:
        return "not started"
    parts = [f"{started:,} started"] + [f"{c:,} {states[i]}" for i, c in enumerate(counts) if i >= 2 and c]
    return " · ".join(parts)


def ext(url: str | None, text: str, cls: str = "") -> str:
    """A benchmark's own website, opened in a new tab; plain text when the registry records none."""
    c = f' class="{cls}"' if cls else ""
    if not url:
        return f'<span{c}>{text}</span>'
    return f'<a{c} href="{e(url)}" target="_blank" rel="noopener">{text}</a>'


def bench_table(rows: list[dict], states: list[str], root: str, tid: str = "", sat: bool = True) -> str:
    """rows: [{id, name, website, year, sim, sim_full, engine, engine_full, n, counts [5], progress (0-1), b (view),
    saturation}] -> the benchmark Ledger (one row per benchmark; works without JavaScript)."""
    out = []
    for r in rows:
        out.append(
            f'<tr data-b="{e(r["id"])}" data-year="{r["year"] or 0}" data-n="{r["n"]}" data-p="{r["progress"]:.6f}" '
            f'data-name="{e(r["name"].lower())}" data-s="{e((r["name"] + " " + r["id"] + " " + r["sim_full"] + " " + r["engine_full"]).lower())}">'
            f'<td class="c-b">{ext(r.get("website"), e(r["name"]), "scene")}{engine_tags(r["b"])}</td>'
            f'<td class="n c-y" data-l="Year">{e(r["year"] or "–")}</td>'
            f'<td class="c-se" data-l="Simulator · engine"><span class="mono" title="{e(r["sim_full"])}">{e(r["sim"])}</span>'
            f'<span class="sub" title="{e(r["engine_full"])}">{e(r["engine"])}</span></td>'
            f'<td class="n c-n" data-l="Cases">{r["n"]:,}</td>'
            f'<td class="c-pr" data-l="Progress">{bar(r["counts"], states)}<span class="sub">{e(progress_text(r["counts"], states))}</span></td>'
            + (f'<td class="c-sat" data-l="Saturation">{sat_short(r.get("saturation"))}</td>' if sat else "") +
            f'<td class="c-x"><button type="button" class="exp" hidden aria-expanded="false">show cases</button></td></tr>')
    head = ('<thead><tr><th>Benchmark</th><th class="n">Year</th><th>Simulator · engine</th><th class="n">Cases</th>'
            f'<th>Progress</th>{"<th>Saturation</th>" if sat else ""}<th><span class="vh">Cases</span></th></tr></thead>')
    return f'<div class="tw"><table class="btab"{f" id={tid}" if tid else ""}>{head}<tbody>{"".join(out)}</tbody></table></div>'


def home(v: dict, root: str) -> str:
    """v: states [5 labels], counts {state: n}, totals {simulations, benchmarks, findings, verified, prs_open, prs_merged},
    bstats {benchmarks, started, verified, merged}, map_blocks [{i, id, name, href, year, sim, engine, n, counts [5],
    large, wide, b, website}], map_json (str), bench_rows (see bench_table), frameworks [{id, name}], fw_legend"""
    t, cnt, bs, st = v["totals"], v["counts"], v["bstats"], v["states"]
    sq = "".join(f'<span><i class="sq s{i}"></i>{e(s)} <b class="mono">{cnt.get(s, 0):,}</b></span>' for i, s in enumerate(st))
    blocks = []
    for m in v["map_blocks"]:
        c = m["counts"]
        mini = f'{m["n"]:,}' + (f' · <b>{sum(c[1:]):,} started</b>' if sum(c[1:]) else "")
        # flex row packing: each block starts at a width that suits its square count and grows to fill its row,
        # so rows end flush whatever the mix of sizes; the canvas re-flows to the final width
        n = m["n"]
        basis = 220 if n <= 150 else 300 if n <= 400 else 460
        full = m["large"] or m.get("full")
        cls = "mb wide" if full else ("mb big" if n > 300 else "mb")
        sty = "" if full else f' style="flex:{basis / 100:g} 1 {basis}px"'
        inner = (f'<div class="sum">{bar(c, st)}</div><button type="button" data-expand="{m["i"]}">Draw all {m["n"]:,} squares</button>'
                 if m["large"] else "")
        blocks.append(f'<div class="{cls}"{sty}><div class="t">{ext(m.get("website"), e(m["name"]))}<span class="c">{mini}</span></div>'
                      f'<div class="m" title="{e(m["sim_full"])} · {e(m["engine_full"])}">{e(m["year"] or "")} · {e(m["sim"])} · {e(m["engine"])}'
                      f'{" · engine closed" if m["b"].get("engine_closed") else ""}</div>'
                      f'<div class="cells" data-b="{m["i"]}"{" data-large=1" if m["large"] else ""}>{inner}</div></div>')
    chips = "".join(f'<label><input type="radio" name="fs" value="{e(s)}"{" checked" if s == "" else ""}> {e(lbl)}<b>{n:,}</b></label>'
                    for s, lbl, n in [("", "All", t["simulations"])] + [(s, s, cnt.get(s, 0)) for s in st])
    fopts = "".join(f'<option value="{e(f["id"])}">{e(f["name"])}</option>' for f in v["frameworks"])
    body = f"""<section class="cover" aria-labelledby="h-cover"><div class="wrap">
<h1 id="h-cover">Every open robot benchmark runs on a simulator. Is its physics right?</h1>
<p class="lead">The sim2real gap is one of the main hurdles in training models for robotics. <b>Our goal is to fix that.</b></p>
<p class="vh">Frontier models have superb coding and algorithm skills, strong video understanding, and PhD-level physics
understanding. Combining these enables finding gaps in open-source simulators.</p>
<div class="mix" aria-hidden="true"><span class="who">Frontier models</span>
<span class="cap" style="--i:0">coding &amp; algorithms</span><span class="op" style="--i:0">+</span>
<span class="cap" style="--i:1">video understanding</span><span class="op" style="--i:1">+</span>
<span class="cap" style="--i:2">PhD-level physics</span><span class="op eq" style="--i:2">→</span>
<span class="res"><svg viewBox="0 0 40 16" width="40" height="16"><path class="real" d="M1 11 C8 11 10 5 16 5 S26 12 32 9 S38 6 39 6"/>
<path class="sim" d="M1 11 C8 11 10 5 16 5 S26 12 32 9 S38 6 39 6"/></svg>finding gaps in open-source simulators</span></div>
<p class="close">We believe this should be a community effort: all of us benefit from open, high-fidelity simulators.</p>
<div class="hl" aria-label="Progress by benchmark">
<div><b>{bs["benchmarks"]}</b><span>benchmarks</span></div><div><b>{bs["started"]}</b><span>with work started</span></div>
<div><b>{bs["verified"]}</b><span>with a verified finding</span></div><div><b>{bs["merged"]}</b><span>with a merged fix</span></div></div>
<div class="map" aria-label="Coverage map: one square per simulation, grouped by benchmark, newest benchmark first">
<div class="map-h"><span class="eyebrow">Coverage · one square = one case · newest benchmark first</span>
<span class="map-f">{sq}</span></div>
<div class="mapgrid">{"".join(blocks)}</div></div>
</div></section>
<div class="tip" id="tip" role="status"></div>
<section id="tracker" class="tracker"><div class="wrap">
<div class="sec-head"><h2>Benchmarks</h2><span class="eyebrow">{bs["benchmarks"]} benchmarks · {t["simulations"]:,} cases</span></div>
<form class="tools" onsubmit="return false"><label class="search" for="q">Search <input id="q" type="search" placeholder="benchmark, simulator, engine, or a case id…"></label>
<label class="sel">Sort <select id="sort"><option value="year">newest first</option><option value="n">most cases</option><option value="p">most progress</option><option value="name">name</option></select></label>
<select id="ff" aria-label="Framework"><option value="">Any framework</option>{fopts}</select>
<div class="chips" role="group" aria-label="Case state">{chips}</div></form>
{bench_table(v["bench_rows"], st, root, "bt", sat=False)}
<p class="sub nomatch" id="nob" hidden>No benchmark matches.</p>
<div id="cases" class="cases" hidden><div class="sec-head sm"><h3>Matching cases</h3><span class="eyebrow" id="ccount"></span></div>
<div class="tw"><table class="ledger">{LEDGER_HEAD}<tbody id="rows"></tbody></table></div><div class="more" id="more"></div>{legend(v["fw_legend"])}</div>
</div></section>
<section id="correct" class="correct"><div class="wrap"><div class="sec-head"><h2>Correct a simulation</h2></div>
<p>Paste this prompt into your coding agent. It sets up the repository, lets you choose a framework and an open simulation,
and stops for your verification before anything is sent upstream.</p>
{prompt_box(v["prompt"])}</div></section>
<script type="application/json" id="cov">{v["map_json"]}</script>"""
    return page("Coverage by benchmark", body, root, "sims",
                scripts=f'<script src="{root}static/site.js" data-root="{root}" defer></script>')


def _yn(x) -> str:
    return "not asked yet" if x is None else ("yes" if x else "no")


def simulation_page(v: dict, root: str) -> str:
    """v: b (benchmark view, website), case {id, description}, state, scene, counters, runs [{id, framework
    {name, version, commit}, contributor, status, started, updated, simulator, timeline [{label, cls, value, agent}],
    slots [{label, launched_by, status, cli, model, tested}], findings [{id, title, claim, status, href, hv, pr}],
    results_href}]"""
    b, c = v["b"], v["counters"]
    runs = []
    for r in v["runs"]:
        sim = r.get("simulator") or {}
        pinned = f'<a href="{e(sim.get("commit_href"))}">{e((sim.get("commit") or "")[:12])}</a>' if sim.get("commit") else ""
        by = f'<a href="https://github.com/{e(r["contributor"])}">@{e(r["contributor"])}</a>' if r.get("contributor") else ""
        meta = "".join(f"<span>{k} <b>{x}</b></span>" for k, x in (
            ("framework", e(f'{r["framework"]["name"]} {r["framework"]["version"]}')),
            ("simulator", e(" ".join(str(z) for z in (sim.get("name"), sim.get("version")) if z))), ("pinned", pinned),
            ("engine", e(" ".join(str(z) for z in (sim.get("engine"), sim.get("engine_version")) if z))), ("by", by),
            ("dates", e(f'{(r.get("started") or "")[:10]} to {(r.get("updated") or "")[:10]}'))) if x)
        tl = "".join(f'<li class="{e(p["cls"])}"><span class="k">{e(p["label"])}</span><span class="v">{e(p["value"])}</span>'
                     f'<span class="a">{e(p["agent"])}</span></li>' for p in r["timeline"])
        slots = "".join(
            f'<tr><td>{e(s["label"])}</td><td>{"you (the user)" if s["launched_by"] == "user" else "the framework"}</td>'
            f'<td class="mono">{e(s["cli"]) if s["status"] == "recorded" else "not run yet"}'
            f'{" (untested template)" if s.get("tested") is False else ""}</td><td class="mono">{e(s.get("model") or "")}</td></tr>'
            for s in r["slots"])
        finds = []
        for f in r["findings"]:
            if examined(f):
                finds.append(f'<div class="finding"><span class="scene"><a href="{root}{e(f["href"])}">{e(f["id"])}</a> {e(f.get("title") or "")}</span>'
                             f'<span class="st open">case examined: {e(f["status"].replace("_", " "))}</span>'
                             f'<p class="claim">{e(f["claim"])}</p></div>')
                continue
            hv = f.get("hv") or {}
            pr = f'; upstream PR {e(pr_state(f.get("pr")))}' if f.get("pr") else ""
            finds.append(f'<div class="finding"><span class="scene"><a href="{root}{e(f["href"])}">{e(f["id"])}</a> {e(f.get("title") or "")}</span>'
                         f'<span class="st {"verified" if hv.get("finding_real") else "open"}">{e(f["status"].replace("_", " "))}</span>'
                         f'<p class="claim">{e(f["claim"])}<small>Human verification: finding real {_yn(hv.get("finding_real"))}; '
                         f'correction may be sent {_yn(hv.get("correction_ok"))}{pr}</small></p></div>')
        finds_html = "".join(finds) or '<div class="pad sub">No findings yet.</div>'
        if r.get("candidates"):
            finds_html += ('<details class="pad cands"><summary>Suspected gaps the run listed (' + str(len(r["candidates"])) +
                           ')</summary><ul>' + "".join(f'<li><span class="mono">{e(k["id"])}</span> {e(k["title"])}</li>'
                                                       for k in r["candidates"]) + '</ul></details>')
        res = f'<a href="{e(r["results_href"])}">results folder</a>' if r.get("results_href") else "results not submitted yet"
        runs.append(f"""<div class="box"><h4><span>Run {e(r["id"])}</span><span>{e(r.get("status") or "")} · {res}</span></h4>
<div class="pad"><div class="meta">{meta}</div></div>
<ol class="tl" aria-label="Phase timeline">{tl}</ol></div>
<div class="grid2"><div class="box"><h4><span>Findings and cases examined</span><span>{len(r["findings"])}</span></h4><div class="findings">{finds_html}</div></div>
<div class="box"><h4><span>Agents (the framework's agent signature)</span></h4><div class="tw"><table><thead><tr><th>Slot</th><th>Started by</th><th>Agent</th><th>Model</th></tr></thead><tbody>{slots}</tbody></table></div></div></div>""")
    scene = f'<span>scene <b>{e(v["scene"])}</b></span>' if v.get("scene") else ""
    body = f"""<div class="wrap page"><div><p class="crumbs"><a href="{root}index.html#tracker">Benchmarks</a> /
{ext(b.get("website"), e(b["name"]))} / {e(v["case"]["id"])}</p>
<div class="ihead"><div><div class="eyebrow">Simulation</div><h2 class="mono">{e(b["name"])} · {e(v["case"]["id"])}</h2>
<div class="meta"><span>{e(v["case"].get("description") or "")}</span>{scene}</div></div>
{state_badge(v["state"])}</div></div>
<div class="strip"><div><b>{c["runs"]}</b><span>runs</span></div><div><b>{c["findings"]}</b><span>findings</span></div>
{f'<div><b>{c["examined"]}</b><span>cases examined, no finding</span></div>' if c.get("examined") else ""}
<div><b>{c["verified"]}</b><span>verified by a human</span></div><div><b>{c["corrections_verified"]}</b><span>corrections cleared to send</span></div>
<div><b>{c["prs_open"]} / {c["prs_merged"]}</b><span>PRs open / merged</span></div></div>
{"".join(runs)}</div>"""
    return page(f'{v["case"]["id"]} ({b["name"]})', body, root, "sims")


NOT_A_FINDING = ("not_a_bug", "rejected", "withdrawn")   # as tools/ss2r_registry.py: a case examined, not a finding


def examined(f: dict) -> bool:
    return f.get("status") in NOT_A_FINDING


def pr_state(pr: dict | None) -> str:
    """An upstream PR's state; null until the daily tracker has read it."""
    return (pr or {}).get("state") or "not yet tracked"


def finding_page(v: dict, root: str) -> str:
    """v: b (website), case, sim_href, run_id, f {id, title, claim, status}, videos [{label, href}], video_note,
    explanation_href, explanation_external, hv, correction (+ diff_href), pr, contributor, links [{label, href}]"""
    f = v["f"]
    if v["videos"]:
        figs = "".join(f'<figure><video controls muted loop playsinline preload="metadata" src="{e(x["href"])}"></video>'
                       f'<figcaption><span>{e(x["label"])}</span></figcaption></figure>' for x in v["videos"])
        one = " one" if len(v["videos"]) == 1 else ""
        vids = f'<div class="vbig{one}">{figs}</div><p class="sub">{e(v["video_note"])}</p>'
    else:
        vids = '<div class="ph-empty">Before / after videos: not submitted yet.</div>'
    eh = v.get("explanation_href")
    if eh and not v.get("explanation_external"):
        # sandbox without allow-scripts: the explanation can never run script (the validator also refuses any); the
        # same origin lets its media load and lets this page fit the frame to the explanation's height.
        fit = "try{var d=this.contentDocument.documentElement;this.style.height=(d.scrollHeight+24)+'px'}catch(x){}"
        expl = (f'<iframe class="expl" sandbox="allow-same-origin allow-popups allow-popups-to-escape-sandbox" '
                f'referrerpolicy="no-referrer" src="{e(eh)}" title="Explanation of {e(f["id"])}" onload="{e(fit)}"></iframe>'
                f'<p class="sub"><a href="{e(eh)}">Open the explanation on its own page</a></p>')
    elif eh:
        expl = f'<p><a href="{e(eh)}">Read the explanation (hosted elsewhere)</a></p>'
    else:
        expl = '<div class="ph-empty">Explanation: not submitted yet.</div>'
    hv = v.get("hv") or {}
    if hv:
        who = f'<dt>verified by</dt><dd>@{e(hv["by"])}</dd>' if hv.get("by") else ""
        hv_html = (f'<dl class="kv">{who}'
                   f'<dt>finding is real</dt><dd>{_yn(hv.get("finding_real"))} {e((hv.get("finding_date") or "")[:10])}</dd>'
                   f'<dt>correction may be sent</dt><dd>{_yn(hv.get("correction_ok"))} {e((hv.get("correction_date") or "")[:10])}</dd>'
                   f'<dt>note</dt><dd>{e(hv.get("note") or "")}</dd></dl>')
    else:
        hv_html = '<div class="pad sub">Not asked yet.</div>'
    cor = v.get("correction") or {}
    if cor:
        rv = cor.get("review") or {}
        rv = cor.get("review") or {}
        cost = (f'{e(cor["cost_pct"])} %' if cor.get("cost_pct") is not None else
                "within the limit, by the Reviewer's F2" if rv.get("outcome") == "approve" and "F2 yes" in (rv.get("summary") or "")
                else "not reported")
        diff = f'<a href="{e(cor["diff_href"])}">diff</a> ' if cor.get("diff_href") else ""
        cor_html = (f'<dl class="kv"><dt>status</dt><dd>{e(cor.get("status"))}</dd><dt>review</dt>'
                    f'<dd>{e(rv.get("outcome") or "not yet")} {e(rv.get("summary") or "")}</dd>'
                    f'<dt>run-time cost</dt><dd>{cost} (limit 5 %)</dd><dt>change</dt><dd>{diff}{e(cor.get("branch") or "")}</dd>'
                    f'<dt>level</dt><dd>{e(cor.get("level") or "")}</dd></dl>')
    else:
        cor_html = '<div class="pad sub">No correction yet.</div>'
    pr = v.get("pr")
    if pr:
        credit = "@" + e(v["contributor"]) if v.get("contributor") else ""
        pr_html = (f'<dl class="kv"><dt>pull request</dt><dd><a href="{e(pr["url"])}">{e(pr["url"].replace("https://github.com/", ""))}</a></dd>'
                   f'<dt>state</dt><dd>{e(pr_state(pr))} {e((pr.get("merged_at") or "")[:10])}</dd>'
                   f'<dt>credit</dt><dd>{credit}</dd></dl>')
    else:
        pr_html = ('<div class="pad sub">Not sent. An upstream PR is opened only after a human verified the finding '
                   'and the correction.</div>')
    links = " · ".join(f'<a href="{e(l["href"])}">{e(l["label"])}</a>' for l in v["links"] if l.get("href"))
    links_html = f'<p class="links">{links}</p>' if links else ""
    body = f"""<div class="wrap page"><div><p class="crumbs"><a href="{root}index.html#tracker">Benchmarks</a> /
{ext(v["b"].get("website"), e(v["b"]["name"]))} / <a href="{root}{e(v["sim_href"])}">{e(v["case"]["id"])}</a> / {e(f["id"])}</p>
<div class="eyebrow">{"Case examined" if examined(f) else "Finding"} · run {e(v["run_id"])} · {e(f["status"].replace("_", " "))}</div>
<h2>{e(f.get("title") or f["id"])}</h2><p class="claim">{e(f["claim"])}</p></div>
{vids}
<div class="box"><h4><span>Explanation</span></h4><div class="pad">{expl}</div></div>
<div class="grid2"><div class="box"><h4><span>Human verification</span></h4>{hv_html}</div>
<div class="box"><h4><span>Correction</span></h4>{cor_html}</div></div>
<div class="box"><h4><span>Upstream pull request</span></h4>{pr_html}</div>
{links_html}</div>"""
    kind = "case examined" if examined(f) else "finding"
    return page(f'{f["id"]}, {kind} ({v["b"]["name"]})', body, root, "sims")


def frameworks_page(v: dict, root: str) -> str:
    """v: frameworks [{id, name, version, description, readme_href, phases [{name, actor, summary}], slots
    [{label, launched_by, does, suggested}], contract [(label, text)]}], contract_href.
    Compact: one framework is a header line, its phase line, and two collapsed details."""
    out = []
    for f in v["frameworks"]:
        loop = "".join(f'<li{" class=human" if p["actor"] == "human" else ""}>{e(p["name"])}</li>'
                       for p in f["phases"])
        sl = []
        for s in f["slots"]:
            sg = s.get("suggested") or {}
            sugg = " · ".join(x for x in (sg.get("cli"), sg.get("model")) if x) or "asked"
            sl.append(f'<tr><td>{e(s["label"])}</td><td>{"you" if s["launched_by"] == "user" else "the framework"}</td>'
                      f'<td>{e(s["does"])}</td><td class="mono">{e(sugg)}</td></tr>')
        ct = "".join(f"<dt>{e(k)}</dt><dd>{e(t)}</dd>" for k, t in f["contract"])
        out.append(f"""<article class="fwk"><div class="fwk-h"><h3>{e(f["name"])}</h3><span class="mono sub">v{e(f["version"])}</span>
<a href="{e(f["readme_href"])}">README</a></div>
<ol class="phl" aria-label="{e(f["name"])} phases">{loop}</ol>
<div class="fwk-d"><details><summary>Contract</summary><dl class="kv">{ct}</dl></details>
<details><summary>Agent signature · {len(f["slots"])} slots</summary><div class="tw"><table><thead><tr><th>Slot</th><th>Started by</th><th>What it does</th><th>Suggested</th></tr></thead><tbody>{"".join(sl)}</tbody></table></div></details></div></article>""")
    body = f"""<section><div class="wrap"><div class="sec-head"><h2>Frameworks</h2></div>
<p>A framework takes one simulation from "suspected wrong" to "fixed upstream". Every framework must deliver, per finding,
an explanation file, before and after videos, and a human's verification before any upstream pull request. It asks
the user which coding agents to use, and at the end of a run it asks for improvements to itself.</p>
{"".join(out)}
<div class="propose"><span>Have a different method? Frameworks are accepted by proposal and review.</span><a class="btn" href="{e(v["contract_href"])}">The framework contract</a></div></div></section>"""
    return page("Frameworks", body, root, "frameworks")


def prompt_box(prompt: str) -> str:
    """The start prompt in a code box with a copy button (clipboard, else the text is selected for the user to copy)."""
    return f"""<div class="prompt"><div class="prompt-h"><span class="eyebrow">Prompt · paste into any coding agent</span>
<button type="button" class="btn copy" id="copy-prompt">Copy prompt</button></div><pre id="start-prompt">{e(prompt)}</pre></div>
<script>(function () {{
  var b = document.getElementById("copy-prompt"), pre = document.getElementById("start-prompt");
  function done(t) {{ b.textContent = t; setTimeout(function () {{ b.textContent = "Copy prompt"; }}, 2000); }}
  function select() {{
    var r = document.createRange(); r.selectNodeContents(pre);
    var s = window.getSelection(); s.removeAllRanges(); s.addRange(r);
    try {{ if (document.execCommand("copy")) return done("Copied"); }} catch (x) {{}}
    done("Selected: press Ctrl+C");
  }}
  b.addEventListener("click", function () {{
    if (navigator.clipboard && window.isSecureContext) navigator.clipboard.writeText(pre.textContent).then(function () {{ done("Copied"); }}, select);
    else select();
  }});
}})();</script>"""
