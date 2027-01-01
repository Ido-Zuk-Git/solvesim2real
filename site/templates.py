"""Render the registry views as static pages."""

from __future__ import annotations

import json
from html import escape
from typing import Any

SITE_NAME = "solvesim2real"
SITE_URL = "https://solvesim2real.com"
SITE_DESC = "Open-source community effort to close the sim2real gap: find and fix physics bugs in open-source robot simulators."
# What a shared link shows in a message: the hero's two grippers and cube (static/og.png, 1200 x 630).
SHARE = (
    f'<meta name="description" content="{SITE_DESC}"><meta property="og:type" content="website">'
    f'<meta property="og:site_name" content="{SITE_NAME}"><meta property="og:title" content="{{title}}">'
    f'<meta property="og:description" content="{SITE_DESC}"><meta property="og:image" content="{SITE_URL}/static/og.png">'
    f'<meta property="og:image:width" content="1200"><meta property="og:image:height" content="630">'
    f'<meta property="og:image:alt" content="A simulated robot gripper and a real one reach for the same cube.">'
    f'<meta name="twitter:card" content="summary_large_image">'
)
STATE_CLASS = {"not started": "open", "work started": "prog", "PR sent": "propen", "PR merged": "merged"}  # build.STATES
STATES = list(STATE_CLASS)
_BUILT = {"stamp": "", "repo": ""}
CLOSED_TAG = (
    ' <span class="tag closed" title="closed physics engine: '
    "corrections can only go to the benchmark's own code\">engine closed</span>"
)


def set_built(stamp: str, repo: str) -> None:
    _BUILT.update(stamp=stamp, repo=repo)


def e(x: object) -> str:
    return escape("" if x is None else str(x), quote=True)


MARK = """<svg class="mark" aria-hidden="true" width="32" height="32" viewBox="0 0 32 32" fill="none">
  <path d="m16 2 13 7v14l-13 7Z" fill="currentColor" fill-opacity=".14"/>
  <g stroke="currentColor" stroke-width="1.55" stroke-linejoin="round">
    <path d="m16 2 13 7v14l-13 7V16l13-7"/><path d="M16 2 3 9v14l13 7M3 9l13 7" stroke-dasharray="1.3 2.3"/>
  </g><path d="m16 10 5.5 3-5.5 3-5.5-3Z" fill="currentColor"/>
</svg>"""


GH_MARK = (  # the GitHub mark, for the nav link
    '<svg viewBox="0 0 16 16" width="20" height="20" aria-hidden="true" focusable="false"><path fill="currentColor" d="M8'
    " 0C3.58 0 0 3.58 0 8c0 3.54 2.29 6.53 5.47 7.59.4.07.55-.17.55-.38"
    " 0-.19-.01-.82-.01-1.49-2.01.37-2.53-.49-2.69-.94-.09-.23-.48-.94-.82-1.13-.28-.15-.68-.52-.01-.53.63-.01 1.08.58"
    " 1.23.82.72 1.21 1.87.87 2.33.66.07-.52.28-.87.51-1.07-1.78-.2-3.64-.89-3.64-3.95"
    " 0-.87.31-1.59.82-2.15-.08-.2-.36-1.02.08-2.12 0 0 .67-.21 2.2.82.64-.18 1.32-.27 2-.27s1.36.09 2 .27c1.53-1.04"
    " 2.2-.82 2.2-.82.44 1.1.16 1.92.08 2.12.51.56.82 1.27.82 2.15 0 3.07-1.87 3.75-3.65 3.95.29.25.54.73.54 1.48 0"
    ' 1.07-.01 1.93-.01 2.2 0 .21.15.46.55.38A8.01 8.01 0 0 0 16 8c0-4.42-3.58-8-8-8Z"/></svg>'
)


def page(title: str, body: str, root: str, active: str = "", scripts: str = "") -> str:
    """root: relative path from this page to the site root ('' or '../' ...)."""
    nav = "".join(
        f'<a href="{root}{h}"{" aria-current=page" if k == active else ""}>{lbl}</a>'
        for k, h, lbl in (
            ("sims", "index.html", "Coverage"),
            ("examples", "examples/index.html", "Examples"),
            ("leaderboard", "leaderboard/index.html", "Leaderboard"),
            ("frameworks", "frameworks/index.html", "Frameworks"),
            ("contribute", "index.html#correct", "Contribute"),
        )
    )
    nav += f'<a class="gh" href="{e(_BUILT["repo"])}" aria-label="GitHub" title="GitHub">{GH_MARK}</a>'
    # a shared link to the home page is titled with the site's purpose, any other page with its own title
    share_title = (
        "SolveSim2Real: open-source community effort to close the sim2real gap" if root == "" else f"{title} · {SITE_NAME}"
    )
    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8">\
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>{e(title)} · {SITE_NAME}</title>{SHARE.format(title=e(share_title))}\
<link rel="stylesheet" href="{root}static/style.css"></head>
<body><header class="top"><div class="wrap"><a class="brand" href="{root}index.html">{MARK}<span>solve<b>sim2real</b></span></a>
<nav aria-label="Main">{nav}</nav></div></header>
<main>{body}</main>
{scripts}<script src="{root}static/site.js" data-root="{root}" defer></script>
</body></html>
"""


def state_badge(state: str) -> str:
    return f'<span class="st {STATE_CLASS.get(state, "open")}">{e(state)}</span>'


def phase_strip(strip: list[dict[str, Any]] | None, fw_name: str | None = None) -> str:
    """strip: [{short, title, cls ('d' done, 'h' human done, 'r' running, 'w' waiting, 'f' failed, '' none), code}]"""
    if not strip:
        return '<div class="phs zero" aria-label="Not started"></div><span class="fw none">not started</span>'
    cells = "".join(
        f'<li class="{e(p["cls"])}" title="{e(p["title"])}"><i>{e(p["short"])}</i><b>{e(p["code"])}</b></li>' for p in strip
    )
    return f'<ol class="phs" aria-label="Phases">{cells}</ol><span class="fw">{e(fw_name or "")}</span>'


def engine_tags(b: dict[str, Any]) -> str:
    return CLOSED_TAG if b.get("engine_closed") else ""


LEDGER_HEAD = (
    "<thead><tr><th>Simulation</th><th>Engine</th><th>Phases · agent per phase · framework</th>"
    '<th class="n" title="Findings">Find.</th><th class="n" title="Findings verified by a human">Ver.</th>'
    '<th class="n" title="Upstream PRs sent / merged">PRs</th><th>State</th></tr></thead>'
)


def legend(fw_legend: str) -> str:
    return (
        f'<div class="legend"><span><i class="sw d"></i>done</span><span><i class="sw h"></i>human verification</span>'
        f'<span><i class="sw r"></i>running</span><span><i class="sw"></i>not reached</span><span>{e(fw_legend)}</span>'
        "<span>cc Claude Code · cx Codex · ge Gemini CLI · hu human</span></div>"
    )


SAT_LABEL = {
    "not_saturated": "not saturated",
    "saturated": "saturated",
    "borderline": "borderline",
    "no_standard_score": "training suite, no standard score",
    "unknown": "no recent score found",
}


def sat_short(sat: dict[str, Any] | None, link: bool = True) -> str:
    """The compact saturation cell: status, and the best reported score as a tooltip with its source link."""
    if not sat:
        return '<span class="sub">–</span>'
    st = sat.get("status") or ""
    lbl = SAT_LABEL.get(st, st or "–")
    cls = {"not_saturated": "ok", "borderline": "bd", "saturated": "bd"}.get(st, "na")
    best = sat.get("best_reported") or ""
    txt = f'<span class="sat {cls}" title="{e(best)}">{e(lbl)}</span>'
    if link and sat.get("source") and str(sat["source"]).startswith("http"):
        txt += f' <a class="src" href="{e(sat["source"])}" title="Source of the best reported score">source</a>'
    return txt


def plural(n: int, word: str) -> str:
    return f"{n:,} {word}{'' if n == 1 else 's'}"


def bar(counts: list[int], states: list[str]) -> str:
    tot = max(1, sum(counts))
    return (
        '<span class="sbar" aria-hidden="true">'
        + "".join(
            f'<i style="width:{100 * c / tot:.3f}%;background:var(--s{i})" title="{e(states[i])}: {c:,}"></i>'
            for i, c in reversed(list(enumerate(counts)))
            if c and i
        )
        + "</span>"
    )  # most advanced state first, from the left


def progress_text(counts: list[int], states: list[str]) -> str:
    started = sum(counts[1:])
    if not started:
        return "not started"
    parts = [f"{started:,} started"] + [f"{c:,} with {states[i]}" for i, c in enumerate(counts) if i >= 2 and c]
    return " · ".join(parts)


def ext(url: str | None, text: str, cls: str = "") -> str:
    """A benchmark's own website, opened in a new tab; plain text when the registry records none."""
    c = f' class="{cls}"' if cls else ""
    if not url:
        return f"<span{c}>{text}</span>"
    return f'<a{c} href="{e(url)}" target="_blank" rel="noopener">{text}</a>'


def bench_table(rows: list[dict[str, Any]], states: list[str], tid: str = "", sat: bool = True) -> str:
    """rows: [{id, i (index in data/index.json), name, website, year, sim, sim_full, engine, engine_full, n, counts [4]
    (STATES), progress (0-1), b (view), saturation}] -> the benchmark Ledger (one row per benchmark; works without JavaScript)."""
    out = []
    for r in rows:
        out.append(
            f'<tr data-b="{e(r["id"])}" data-i="{r["i"]}" data-c="{",".join(map(str, r["counts"]))}" '
            f'data-year="{r["year"] or 0}" data-n="{r["n"]}" data-p="{r["progress"]:.6f}" '
            f'data-name="{e(r["name"].lower())}" '
            f'data-s="{e((r["name"] + " " + r["id"] + " " + r["sim_full"] + " " + r["engine_full"]).lower())}">'
            f'<td class="c-b">{ext(r.get("website"), e(r["name"]), "scene")}{engine_tags(r["b"])}</td>'
            f'<td class="c-se" data-l="Simulator · engine"><span class="mono" title="{e(r["sim_full"])}">{e(r["sim"])}</span>'
            f'<span class="sub" title="{e(r["engine_full"])}">{e(r["engine"])}</span></td>'
            f'<td class="n c-n" data-l="Cases">{r["n"]:,}</td>'
            f'<td class="c-pr" data-l="Progress">{bar(r["counts"], states)}'
            f'<span class="sub">{e(progress_text(r["counts"], states))}</span></td>'
            + (f'<td class="c-sat" data-l="Saturation">{sat_short(r.get("saturation"))}</td>' if sat else "")
            + '<td class="c-x"><button type="button" class="exp" hidden aria-expanded="false">show cases</button></td></tr>'
        )
    head = (
        '<thead><tr><th>Benchmark</th><th>Simulator · engine</th><th class="n">Cases</th>'
        f'<th>Progress</th>{"<th>Saturation</th>" if sat else ""}<th><span class="vh">Cases</span></th></tr></thead>'
    )
    return (
        f'<div class="tw bench"><table class="btab"{f" id={tid}" if tid else ""}>{head}'
        f"<tbody>{''.join(out)}</tbody></table></div>"
    )


# The home page hero, "the shared grasp" (motion: static/hero.js; styles: the #grasp rules in static/style.css).  The
# caption and label are written here as well, so they are right before the script runs (and without it).
HERO = """<figure id="grasp" role="img" aria-label="@@LABEL@@" data-left="open" data-right="open" data-held="none">
  <svg class="scene" aria-hidden="true" focusable="false" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1150 414">
    <defs>
      <radialGradient id="g-room" cx=".43" cy=".42" r=".76">
        <stop stop-color="#3a4d3e"/><stop offset=".38" stop-color="#2a3e33"/>
        <stop offset=".75" stop-color="#1c3028"/><stop offset="1" stop-color="#10231e"/>
      </radialGradient>
      <radialGradient id="g-halo">
        <stop stop-color="#ffda74" stop-opacity=".42"/><stop offset=".17" stop-color="#efbd59" stop-opacity=".22"/>
        <stop offset=".52" stop-color="#d7ac59" stop-opacity=".08"/><stop offset="1" stop-color="#d7ac59" stop-opacity="0"/>
      </radialGradient>
      <radialGradient id="g-shade">
        <stop stop-color="#040a08" stop-opacity=".76"/><stop offset="1" stop-color="#040a08" stop-opacity="0"/>
      </radialGradient>
      <linearGradient id="g-metal" x1=".15" y1="0" x2=".8" y2="1">
        <stop stop-color="#e3e4d6"/><stop offset=".27" stop-color="#c7cfc2"/>
        <stop offset=".66" stop-color="#a3b2a6"/><stop offset="1" stop-color="#788c81"/>
      </linearGradient>
      <linearGradient id="g-bright" x2=".28" y2="1">
        <stop stop-color="#fff5cc"/><stop offset=".4" stop-color="#d8dcca"/><stop offset="1" stop-color="#abbcb0"/>
      </linearGradient>
      <linearGradient id="g-edge" x2=".3" y2="1">
        <stop stop-color="#899c91"/><stop offset=".45" stop-color="#596e63"/><stop offset="1" stop-color="#35483f"/>
      </linearGradient>
      <linearGradient id="g-rubber" x2=".15" y2="1">
        <stop stop-color="#43564d"/><stop offset=".45" stop-color="#192822"/><stop offset="1" stop-color="#34453c"/>
      </linearGradient>
      <linearGradient id="g-brass" x2=".8" y2="1">
        <stop stop-color="#fff2ac"/><stop offset=".42" stop-color="#f3c433"/><stop offset="1" stop-color="#b78527"/>
      </linearGradient>
      <linearGradient id="g-cube-top" x2=".4" y2="1">
        <stop stop-color="#ffefae"/><stop offset="1" stop-color="#ffdb61"/>
      </linearGradient>
      <linearGradient id="g-cube-side" x2="1" y2=".7">
        <stop stop-color="#c4932e"/><stop offset="1" stop-color="#866025"/>
      </linearGradient>
      <radialGradient id="g-bearing" cx=".34" cy=".25" r=".86">
        <stop stop-color="#e2e3d3"/><stop offset=".57" stop-color="#a8b6a9"/><stop offset="1" stop-color="#687d6e"/>
      </radialGradient>
      <linearGradient id="g-front" gradientUnits="userSpaceOnUse" x1="-1" x2="48">
        <stop stop-color="black"/><stop offset="1" stop-color="white"/>
      </linearGradient>
      <mask id="g-solid-mask" maskUnits="objectBoundingBox" x="-2%" y="-7%" width="104%" height="114%">
        <rect x="-930" y="-145" width="980" height="255" fill="url(#g-front)"/>
      </mask>
      <linearGradient id="g-weld" gradientUnits="userSpaceOnUse" x1="-30" x2="4">
        <stop stop-color="black"/><stop offset=".55" stop-color="white"/><stop offset="1" stop-color="black"/>
      </linearGradient>
      <mask id="g-weld-mask" maskUnits="objectBoundingBox" x="-2%" y="-7%" width="104%" height="114%">
        <rect id="g-contact" x="-930" y="-145" width="980" height="255" fill="url(#g-weld)"/>
      </mask>
      <linearGradient id="g-top-shade" x2="0" y2="1">
        <stop stop-color="#0c1512" stop-opacity=".91"/>\
<stop offset=".43" stop-color="#0c1512" stop-opacity=".76"/><stop offset="1" stop-color="#0c1512" stop-opacity="0"/>
      </linearGradient>
      <linearGradient id="g-fade" x2="0" y2="1">
        <stop offset=".65" stop-color="#09110f" stop-opacity="0"/><stop offset="1" stop-color="#09110f" stop-opacity=".87"/>
      </linearGradient>
      <pattern id="g-returns" width="54" height="51" patternUnits="userSpaceOnUse"></pattern>
      <g id="g-stock"></g>
      <g id="g-cloud"></g>
      <g id="g-cut"></g>
      <pattern id="g-grain" width="117" height="107" patternUnits="userSpaceOnUse"></pattern>
    </defs>
    <rect id="g-backdrop" fill="url(#g-room)"/>
    <g id="g-world">
      <ellipse id="g-glow" cx="18" cy="1" rx="274" ry="208" fill="url(#g-halo)"/>
      <ellipse cx="277" cy="111" rx="362" ry="50" transform="rotate(-10 277 111)" fill="url(#g-shade)"/>
      <g id="g-dust"></g>
      <g id="g-trails"></g>
      <g id="g-left">
        <g id="g-sim-arm">
          <use href="#g-cloud-arm"/>
          <use class="solid" href="#g-arm" mask="url(#g-solid-mask)"/>
          <use class="contact" href="#g-cut-arm" mask="url(#g-weld-mask)"/>
        </g>
        <g id="g-sim-upper">
          <use href="#g-cloud-jaw-upper"/>
          <use class="solid" href="#g-jaw-upper" mask="url(#g-solid-mask)"/>
          <use class="contact" href="#g-cut-jaw-upper" mask="url(#g-weld-mask)"/>
        </g>
        <g id="g-sim-lower">
          <use href="#g-cloud-jaw-lower"/>
          <use class="solid" href="#g-jaw-lower" mask="url(#g-solid-mask)"/>
          <use class="contact" href="#g-cut-jaw-lower" mask="url(#g-weld-mask)"/>
        </g>
      </g>
      <g id="g-right">
        <use href="#g-arm"/>
        <use id="g-real-upper" href="#g-jaw-upper"/>
        <use id="g-real-lower" href="#g-jaw-lower"/>
      </g>
      <g id="g-cube"></g>
      <g id="g-arrivals"></g>
    </g>
    <rect id="g-film" fill="url(#g-grain)" opacity=".33"/>
    <rect width="100%" height="64" fill="url(#g-top-shade)"/>
    <rect id="g-bottom" fill="url(#g-fade)"/>
  </svg>
  <div class="sides" aria-hidden="true"><span>Simulation</span><span>Reality</span></div>
  <span class="hint" aria-hidden="true" hidden>move the cube</span>
  <figcaption aria-hidden="true">
    <span class="pr-caption"><svg width="14" height="16" viewBox="0 0 14 16" fill="none" \
stroke="currentColor" stroke-width="1.35" aria-hidden="true">\
<path d="M3 5v6m4-7h2a2 2 0 0 1 2 2v5M9 1.8 6.8 4 9 6.2"/>\
<circle cx="3" cy="3" r="1.6"/><circle cx="3" cy="13" r="1.6"/><circle cx="11" cy="13" r="1.6"/></svg>\
<span id="g-sent">@@SENT@@</span></span>
    <span class="scope" id="g-scope">@@SCOPE@@</span>
  </figcaption>
</figure>"""


def hero(benchmarks: list[dict[str, Any]]) -> str:
    """benchmarks: [{name, n, sent, merged}] -> the figure, its caption and label filled as static/hero.js fills them."""
    total, sent, merged, nb = (
        sum(b["n"] for b in benchmarks),
        sum(b["sent"] for b in benchmarks),
        sum(b["merged"] for b in benchmarks),
        len(benchmarks),
    )

    def count(n: int, word: str) -> str:
        return f"{n:,} {word}{'' if n == 1 else 's'}"

    status = f"{sent:,} {'fix' if sent == 1 else 'fixes'} sent upstream"
    label = (
        f"A sampled robot gripper and its solid twin reach for the same brass cube. {status}, {merged:,} merged "
        f"across {count(total, 'case')} in {count(nb, 'benchmark')}."
    )
    return (
        HERO.replace("@@LABEL@@", e(label))
        .replace("@@SENT@@", e(status))
        .replace("@@SCOPE@@", e(f"{count(total, 'case')} · {count(nb, 'benchmark')}"))
    )


def home(v: dict[str, Any], root: str) -> str:
    """v: states [4 labels], counts {state: n}, totals {simulations, benchmarks, findings, verified, prs, prs_merged,
    cases_pr}, bstats {benchmarks, started, verified, merged}, hero [{name, n, sent, merged}] (one per benchmark),
    bench_rows (see bench_table), frameworks [{id, name}], fw_legend, prompt, index_json"""
    t, cnt, bs, st = v["totals"], v["counts"], v["bstats"], v["states"]
    hero_json = json.dumps({"benchmarks": v["hero"]}, separators=(",", ":"), ensure_ascii=False).replace("</", "<\\/")
    chips = "".join(
        f'<label><input type="radio" name="fs" value="{e(s)}"{" checked" if s == "" else ""}> {e(lbl)}<b>{n:,}</b></label>'
        for s, lbl, n in [("", "All", t["simulations"])] + [(s, s, cnt.get(s, 0)) for s in st]
    )
    fopts = "".join(f'<option value="{e(f["id"])}">{e(f["name"])}</option>' for f in v["frameworks"])
    index_json = v["index_json"].replace("<", "\\u003c")
    stats = []
    n_cases = t["simulations"]  # the strip counts cases, not benchmarks
    for n, label in (
        (n_cases, "cases"),
        (n_cases - cnt.get(st[0], 0), "with work started"),
        (t["cases_verified"], "with a verified finding"),
        (cnt.get(st[-1], 0), "with a merged fix"),
    ):
        fill = max(100 / 7, 100 * n / max(1, n_cases)) if n else 0  # any progress lights at least one of the 7 dots
        stats.append(
            f"<div><b>{n:,}</b><span>{label}</span>"
            f'<span class="samples" style="--fill:{fill:.3f}%" aria-hidden="true"></span></div>'
        )
    body = f"""<section class="cover" aria-labelledby="h-cover"><div class="wrap intro">
<h1 id="h-cover">Open-source community effort<br> to close the <em>sim2real gap</em></h1>
<p class="lead">The sim2real gap is one of the main hurdles in training models for robotics. <b>Our goal is to fix that.</b></p>
<p class="vh">Frontier models have superb coding and algorithm skills, strong video understanding, and PhD-level physics
understanding. Combining these enables finding gaps in open-source simulators.</p></div>
{hero(v["hero"])}
<div class="wrap"><div class="hl" aria-label="Progress by case">
{"".join(stats)}</div></div>
</section>
<div class="method"><div class="wrap"><div class="mix" aria-hidden="true"><span class="who">Frontier models</span>
<span class="cap">coding &amp; algorithms</span><span class="op">+</span>
<span class="cap">video understanding</span><span class="op">+</span>
<span class="cap">PhD-level physics</span><span class="op eq">→</span>
<span class="res"><svg viewBox="0 0 40 16" width="40" height="16">\
<path class="real" d="M1 11 C8 11 10 5 16 5 S26 12 32 9 S38 6 39 6"/>
<path class="sim" d="M1 11 C8 11 10 5 16 5 S26 12 32 9 S38 6 39 6"/></svg>\
finding gaps in open-source simulators</span></div></div></div>
<script type="application/json" id="case-index">{index_json}</script>
<script type="application/json" id="hero-data">{hero_json}</script>
<section id="tracker" class="tracker"><div class="wrap">
<div class="sec-head"><h2>Benchmarks</h2>\
<span class="eyebrow">{bs["benchmarks"]} benchmarks · {t["simulations"]:,} cases</span></div>
<form class="tools" onsubmit="return false"><label class="search" for="q">Search \
<input id="q" type="search" placeholder="benchmark, simulator, engine, or a case id…"></label>
<label class="sel">Sort <select id="sort"><option value="year">newest first</option>\
<option value="n">most cases</option><option value="p">most progress</option>\
<option value="name">name</option></select></label>
<select id="ff" aria-label="Framework"><option value="">Any framework</option>{fopts}</select>
<div class="chips" role="group" aria-label="Case state">{chips}</div></form>
{bench_table(v["bench_rows"], st, "bt", sat=False)}
<div id="bcases" class="bcases" hidden></div>
<p class="sub nomatch" id="nob" hidden>No benchmark matches.</p>
<div id="cases" class="cases" hidden><div class="sec-head sm">\
<h3>Matching cases</h3><span class="eyebrow" id="ccount" aria-live="polite"></span></div>
<div class="tw"><table class="ledger">{LEDGER_HEAD}<tbody id="rows"></tbody></table></div>\
<div class="more" id="more"></div>{legend(v["fw_legend"])}</div>
</div></section>
<section id="correct" class="correct"><div class="wrap"><div class="correct-intro">\
<div class="sec-head"><h2>Correct a simulation</h2></div>
<p>Paste this prompt into your coding agent. It sets up the repository, lets you choose a framework and an open simulation,
and stops for your verification before anything is sent upstream.</p></div>
{prompt_box(v["prompt"])}</div></section>"""
    return page("Coverage by benchmark", body, root, "sims", scripts=f'<script src="{root}static/hero.js" defer></script>')


def _yn(x: bool | None) -> str:
    return "not asked yet" if x is None else ("yes" if x else "no")


def _finding_link(root: str, f: dict[str, Any]) -> str:
    """Link both the finding ID and its human-readable title so the whole heading is clickable."""
    title = f.get("title") or ""
    label = f'<span class="mono">{e(f["id"])}</span>' + (f" {e(title)}" if title else "")
    return f'<a href="{root}{e(f["href"])}">{label}</a>'


def _finding_summary_item(root: str, f: dict[str, Any]) -> str:
    if examined(f):
        return (
            f'<div class="finding"><span class="scene">{_finding_link(root, f)}</span>'
            f'<span class="st open">case examined: {e(f["status"].replace("_", " "))}</span>'
            f'<p class="claim">{e(f["claim"])}</p></div>'
        )
    hv = f.get("hv") or {}
    pr = f"; upstream PR {e(pr_state(f.get('pr')))}" if f.get("pr") else ""
    return (
        f'<div class="finding"><span class="scene">{_finding_link(root, f)}</span>'
        f'<span class="st {"verified" if hv.get("finding_real") else "open"}">{e(f["status"].replace("_", " "))}</span>'
        f'<p class="claim">{e(f["claim"])}<small>Human verification: finding real {_yn(hv.get("finding_real"))}; '
        f"correction may be sent {_yn(hv.get('correction_ok'))}{pr}</small></p></div>"
    )


def _videos_html(videos: list[dict[str, Any]], note: str, empty_msg: str | None = None) -> str:
    if not videos:
        return f'<div class="ph-empty">{e(empty_msg)}</div>' if empty_msg else ""
    figs = "".join(
        f'<figure><video controls muted loop playsinline preload="metadata" src="{e(x["href"])}"></video>'
        f"<figcaption><span>{e(x['label'])}</span></figcaption></figure>"
        for x in videos
    )
    one = " one" if len(videos) == 1 else ""
    note_html = f'<p class="sub">{e(note)}</p>' if note else ""
    return f'<div class="vbig{one}">{figs}</div>{note_html}'


def _explanation_html(doc: str | None, eh: str | None, fid: str, empty_msg: str | None = None) -> str:
    if doc:
        # The text is in the page, not at an address of its own.  sandbox without allow-scripts: it can never run script (the
        # validator also refuses any); same-origin lets its media load and lets site.js fit the frame height dynamically.
        src_link = f' <a href="{e(eh)}">Source on GitHub</a>' if eh else ""
        return (
            f'<iframe class="expl" sandbox="allow-same-origin allow-popups allow-popups-to-escape-sandbox" '
            f'referrerpolicy="no-referrer" srcdoc="{e(doc)}" title="Explanation of {e(fid)}"></iframe>'
            f'<p class="sub">Written by the contributor of this run.{src_link}</p>'
        )
    if eh:
        return f'<p><a href="{e(eh)}">Read the explanation (not on this website)</a></p>'
    return f'<div class="ph-empty">{e(empty_msg)}</div>' if empty_msg else ""


def _correction_cost(cor: dict[str, Any]) -> str:
    rv = cor.get("review") or {}
    if cor.get("cost_pct") is not None:
        return f"{e(cor['cost_pct'])} %"
    if rv.get("outcome") == "approve" and "F2 yes" in (rv.get("summary") or ""):
        return "within the limit, by the Reviewer's F2"
    return "not reported"


def _finding_facts_html(v: dict[str, Any]) -> str:
    """Compact summary of verification, correction, upstream PR and evidence links, kept above the long explanation."""
    items: list[str] = []
    hv = v.get("hv") or {}
    if hv:
        who = f" by @{e(hv['by'])}" if hv.get("by") else ""
        items.append(
            f"<span>human verification <b>finding real {_yn(hv.get('finding_real'))}; "
            f"correction ok {_yn(hv.get('correction_ok'))}{who}</b></span>"
        )
    cor = v.get("correction") or {}
    if cor:
        parts = [e(cor.get("status") or "in progress")]
        cost = _correction_cost(cor)
        if cost != "not reported":
            parts.append(f"{cost} cost" if cor.get("cost_pct") is not None else cost)
        if cor.get("diff_href"):
            parts.append(f'<a href="{e(cor["diff_href"])}">diff</a>')
        items.append(f"<span>correction <b>{' · '.join(parts)}</b></span>")
    pr = v.get("pr")
    if pr:
        pr_label = e(pr["url"].replace("https://github.com/", ""))
        items.append(f'<span>upstream PR <b><a href="{e(pr["url"])}">{pr_label}</a> ({e(pr_state(pr))})</b></span>')
    links = " · ".join(f'<a href="{e(x["href"])}">{e(x["label"])}</a>' for x in v.get("links") or [] if x.get("href"))
    if links:
        items.append(f"<span>files <b>{links}</b></span>")
    return f'<div class="meta ffacts">{"".join(items)}</div>' if items else ""


def _visual_panel_html(v: dict[str, Any], root: str, idx: int, active: bool) -> str:
    f = v["f"]
    fhref = f"{root}{e(v['href'])}"
    hv = v.get("hv") or {}
    pr = v.get("pr") or {}
    st_cls = (
        "merged"
        if pr.get("state") == "merged"
        else "propen"
        if pr.get("url") and pr.get("state") != "closed"
        else ("verified" if hv.get("finding_real") else "open")
    )
    vids = _videos_html(v.get("videos") or [], v.get("video_note") or "")
    eh, doc = v.get("explanation_href"), v.get("explanation_doc")
    expl_box = ""
    if doc or eh:
        expl = _explanation_html(doc, eh, f["id"])
        expl_box = (
            f'<div class="box expl-box"><h2><span>Explanation</span>'
            f'<span><a href="{fhref}">Standalone page</a></span></h2><div class="pad">{expl}</div></div>'
        )
    facts = _finding_facts_html(v)
    return (
        f'<article class="fpanel" data-fpanel="{idx}"{"" if active else " hidden"}>'
        f'<div class="box fhead"><div class="pad">'
        f'<div class="fhead-top"><span class="eyebrow">Finding · run {e(v["run_id"])} · {e(f["id"])}</span>'
        f'<span class="fhead-right"><span class="st {st_cls}">{e(f["status"].replace("_", " "))}</span>'
        f'<a class="fhead-link" href="{fhref}">Standalone page</a></span></div>'
        f'<h2><a href="{fhref}">{e(f.get("title") or f["id"])}</a></h2>'
        f'<p class="claim">{e(f["claim"])}</p>{facts}</div></div>'
        f"{vids}{expl_box}</article>"
    )


def simulation_page(v: dict[str, Any], root: str) -> str:
    """v: b (benchmark view, website), case {id, description}, state, scene, counters, runs [{id, framework
    {name, version, commit}, contributor, status, started, updated, simulator, timeline [{label, cls, value, agent}],
    slots [{label, launched_by, status, cli, model, tested}], findings [{id, title, claim, status, href, hv, pr}],
    results_href}], visuals (optional ranked finding views shown right below the summary)"""
    b, c = v["b"], v["counters"]
    visuals = v.get("visuals") or []
    has_visuals = bool(visuals)
    runs = []
    for r in v["runs"]:
        sim = r.get("simulator") or {}
        pinned = f'<a href="{e(sim.get("commit_href"))}">{e((sim.get("commit") or "")[:12])}</a>' if sim.get("commit") else ""
        by = f'<a href="https://github.com/{e(r["contributor"])}">@{e(r["contributor"])}</a>' if r.get("contributor") else ""
        meta = "".join(
            f"<span>{k} <b>{x}</b></span>"
            for k, x in (
                ("framework", e(f"{r['framework']['name']} {r['framework']['version']}")),
                ("simulator", e(" ".join(str(z) for z in (sim.get("name"), sim.get("version")) if z))),
                ("pinned", pinned),
                ("engine", e(" ".join(str(z) for z in (sim.get("engine"), sim.get("engine_version")) if z))),
                ("by", by),
                ("dates", e(f"{(r.get('started') or '')[:10]} to {(r.get('updated') or '')[:10]}")),
            )
            if x
        )
        tl = "".join(
            f'<li class="{e(p["cls"])}"><span class="k">{e(p["label"])}</span><span class="v">{e(p["value"])}</span>'
            f'<span class="a">{e(p["agent"])}</span></li>'
            for p in r["timeline"]
        )
        slots = "".join(
            f"<tr><td>{e(s['label'])}</td><td>{'you (the user)' if s['launched_by'] == 'user' else 'the framework'}</td>"
            f'<td class="mono">{e(s["cli"]) if s["status"] == "recorded" else "not run yet"}'
            f"{' (untested template)' if s.get('tested') is False else ''}</td>"
            f'<td class="mono">{e(s.get("model") or "")}</td></tr>'
            for s in r["slots"]
        )
        cands_html = (
            '<details class="pad cands"><summary>Suspected gaps the run listed ('
            + str(len(r["candidates"]))
            + ")</summary><ul>"
            + "".join(f'<li><span class="mono">{e(k["id"])}</span> {e(k["title"])}</li>' for k in r["candidates"])
            + "</ul></details>"
            if r.get("candidates")
            else ""
        )
        res = f'<a href="{e(r["results_href"])}">results folder</a>' if r.get("results_href") else "results not submitted yet"
        agents_table = (
            '<div class="tw"><table><thead><tr><th>Slot</th><th>Started by</th><th>Agent</th><th>Model</th></tr></thead>'
            f"<tbody>{slots}</tbody></table></div>"
        )
        if has_visuals:
            other_finds = [_finding_summary_item(root, f) for f in r["findings"] if not f.get("has_visual")]
            other_html = (
                f'<details class="run-fold"><summary>Other findings &amp; cases examined ({len(other_finds)})</summary>'
                f'<div class="findings">{"".join(other_finds)}</div></details>'
                if other_finds
                else ('<div class="pad sub run-empty">No findings yet.</div>' if not r["findings"] else "")
            )
            runs.append(
                f'<div class="box run-compact"><h2><span>Run {e(r["id"])}</span>'
                f"<span>{e(r.get('status') or '')} · {res}</span></h2>\n"
                f'<div class="pad"><div class="meta">{meta}</div></div>\n'
                f"{other_html}"
                f'<details class="run-fold"><summary>Phase timeline &amp; agents ({len(r["slots"])} slots)</summary>\n'
                f'<ol class="tl" aria-label="Phase timeline">{tl}</ol>{agents_table}</details>{cands_html}</div>'
            )
        else:
            finds_html = (
                "".join(_finding_summary_item(root, f) for f in r["findings"]) or '<div class="pad sub">No findings yet.</div>'
            )
            runs.append(
                f'<div class="box"><h2><span>Run {e(r["id"])}</span><span>{e(r.get("status") or "")} · {res}</span></h2>\n'
                f'<div class="pad"><div class="meta">{meta}</div></div>\n'
                f'<ol class="tl" aria-label="Phase timeline">{tl}</ol></div>\n'
                f'<div class="grid2"><div class="box"><h2><span>Findings and cases examined</span>'
                f'<span>{len(r["findings"])}</span></h2><div class="findings">{finds_html}{cands_html}</div></div>\n'
                f'<div class="box"><h2><span>Agents (the framework\'s agent signature)</span></h2>{agents_table}</div></div>'
            )
    visuals_html = ""
    if has_visuals:
        switch = ""
        if len(visuals) > 1:
            tabs = "".join(
                f'<a class="fswitch-tab" href="{root}{e(item["href"])}" data-fpanel="{i}"'
                f' data-fid="{e(item["f"]["id"])}"{" aria-current=true" if i == 0 else ""}>'
                f'<span class="mono">{e(item["f"]["id"])}</span>'
                f"<span>{e(item['f'].get('title') or item['f']['id'])}</span></a>"
                for i, item in enumerate(visuals)
            )
            switch = f'<nav class="fswitch" aria-label="Choose a finding">{tabs}</nav>'
        panels = "".join(_visual_panel_html(item, root, i, i == 0) for i, item in enumerate(visuals))
        visuals_html = f'<section class="visuals" aria-label="Visual findings">{switch}{panels}</section>'
    scene = f"<span>scene <b>{e(v['scene'])}</b></span>" if v.get("scene") else ""
    body = f"""<header class="mast"><div class="instrument" aria-hidden="true">{MARK}</div>\
<div class="wrap"><p class="crumbs"><a href="{root}index.html#tracker">Benchmarks</a> /
{ext(b.get("website"), e(b["name"]))} / {e(v["case"]["id"])}</p>
<div class="ihead"><div><div class="eyebrow">Simulation</div><h1>{e(b["name"])} · <em>{e(v["case"]["id"])}</em></h1>
<div class="meta"><span>{e(v["case"].get("description") or "")}</span>{scene}</div></div>
{state_badge(v["state"])}</div></div></header>
<div class="wrap page">
<div class="strip"><div><b>{c["runs"]}</b><span>runs</span></div><div><b>{c["findings"]}</b><span>findings</span></div>
{f"<div><b>{c['examined']}</b><span>cases examined, no finding</span></div>" if c.get("examined") else ""}
<div><b>{c["verified"]}</b><span>verified by a human</span></div>\
<div><b>{c["corrections_verified"]}</b><span>corrections cleared to send</span></div>
<div><b>{c["prs"]} / {c["prs_merged"]}</b><span>PRs sent / merged</span></div></div>
{"".join(runs)}{visuals_html}</div>"""
    return page(f"{v['case']['id']} ({b['name']})", body, root, "sims")


NOT_A_FINDING = ("not_a_bug", "rejected", "withdrawn")  # as tools/ss2r_registry.py: a case examined, not a finding


def examined(f: dict[str, Any]) -> bool:
    return f.get("status") in NOT_A_FINDING


def pr_state(pr: dict[str, Any] | None) -> str:
    """An upstream PR's state; null until the daily tracker has read it."""
    return (pr or {}).get("state") or "not yet tracked"


def moved_page(href: str) -> str:
    """Where an explanation used to have a page of its own: leads to its finding's page."""
    return (
        f'<!doctype html><meta charset="utf-8"><title>Moved</title><meta name="robots" content="noindex">'
        f'<meta http-equiv="refresh" content="0; url={e(href)}">'
        f'<p><a href="{e(href)}">This explanation is on its finding\'s page.</a></p>'
    )


def finding_page(v: dict[str, Any], root: str) -> str:
    """v: b (website), case, sim_href, run_id, f {id, title, claim, status}, videos [{label, href}], video_note,
    explanation_doc (its text, shown here) or explanation_href (it is elsewhere), hv,
    correction (+ diff_href), pr, contributor, links [{label, href}]"""
    f = v["f"]
    vids = _videos_html(v["videos"], v["video_note"], empty_msg="Before / after videos: not submitted yet.")
    expl = _explanation_html(
        v.get("explanation_doc"), v.get("explanation_href"), f["id"], empty_msg="Explanation: not submitted yet."
    )
    hv = v.get("hv") or {}
    if hv:
        who = f"<dt>verified by</dt><dd>@{e(hv['by'])}</dd>" if hv.get("by") else ""
        hv_html = (
            f'<dl class="kv">{who}'
            f"<dt>finding is real</dt><dd>{_yn(hv.get('finding_real'))} {e((hv.get('finding_date') or '')[:10])}</dd>"
            f"<dt>correction may be sent</dt><dd>{_yn(hv.get('correction_ok'))} {e((hv.get('correction_date') or '')[:10])}</dd>"
            f"<dt>note</dt><dd>{e(hv.get('note') or '')}</dd></dl>"
        )
    else:
        hv_html = '<div class="pad sub">Not asked yet.</div>'
    cor = v.get("correction") or {}
    if cor:
        rv = cor.get("review") or {}
        cost = _correction_cost(cor)
        diff = f'<a href="{e(cor["diff_href"])}">diff</a> ' if cor.get("diff_href") else ""
        cor_html = (
            f'<dl class="kv"><dt>status</dt><dd>{e(cor.get("status"))}</dd><dt>review</dt>'
            f"<dd>{e(rv.get('outcome') or 'not yet')} {e(rv.get('summary') or '')}</dd>"
            f"<dt>run-time cost</dt><dd>{cost} (limit 5 %)</dd><dt>change</dt><dd>{diff}{e(cor.get('branch') or '')}</dd>"
            f"<dt>level</dt><dd>{e(cor.get('level') or '')}</dd></dl>"
        )
    else:
        cor_html = '<div class="pad sub">No correction yet.</div>'
    pr = v.get("pr")
    if pr:
        credit = "@" + e(v["contributor"]) if v.get("contributor") else ""
        pr_html = (
            f'<dl class="kv"><dt>pull request</dt>'
            f'<dd><a href="{e(pr["url"])}">{e(pr["url"].replace("https://github.com/", ""))}</a></dd>'
            f"<dt>state</dt><dd>{e(pr_state(pr))} {e((pr.get('merged_at') or '')[:10])}</dd>"
            f"<dt>credit</dt><dd>{credit}</dd></dl>"
        )
    else:
        pr_html = (
            '<div class="pad sub">Not sent. An upstream PR is opened only after a human verified the finding '
            "and the correction.</div>"
        )
    links = " · ".join(f'<a href="{e(x["href"])}">{e(x["label"])}</a>' for x in v["links"] if x.get("href"))
    links_html = f'<p class="links">{links}</p>' if links else ""
    body = f"""<header class="mast"><div class="instrument" aria-hidden="true">{MARK}</div>\
<div class="wrap"><p class="crumbs"><a href="{root}index.html#tracker">Benchmarks</a> /
{ext(v["b"].get("website"), e(v["b"]["name"]))} / <a href="{root}{e(v["sim_href"])}">{e(v["case"]["id"])}</a> / {e(f["id"])}</p>
<div class="eyebrow">{"Case examined" if examined(f) else "Finding"} · run {e(v["run_id"])} · \
{e(f["status"].replace("_", " "))}</div>
<h1>{e(f.get("title") or f["id"])}</h1><p class="claim">{e(f["claim"])}</p></div></header>
<div class="wrap page">
{vids}
<div class="box"><h2><span>Explanation</span></h2><div class="pad">{expl}</div></div>
<div class="grid2"><div class="box"><h2><span>Human verification</span></h2>{hv_html}</div>
<div class="box"><h2><span>Correction</span></h2>{cor_html}</div></div>
<div class="box"><h2><span>Upstream pull request</span></h2>{pr_html}</div>
{links_html}</div>"""
    kind = "case examined" if examined(f) else "finding"
    return page(f"{f['id']}, {kind} ({v['b']['name']})", body, root, "sims")


def examples_page(v: dict[str, Any], root: str) -> str:
    """v: examples [{b (website, name), case, f {id, title, claim}, href (finding page), pr {url, state, created_at,
    merged_at}, videos [{label, href}]}], oldest PR first."""
    items = []
    for x in v["examples"]:
        f, pr = x["f"], x["pr"]
        figs = "".join(
            f'<figure><video controls muted loop playsinline preload="metadata" src="{e(y["href"])}"></video>'
            f"<figcaption><span>{e(y['label'])}</span></figcaption></figure>"
            for y in x["videos"]
        )
        one = " one" if len(x["videos"]) == 1 else ""
        items.append(
            f'<div class="box ex"><h2><span>{e(f.get("title") or f["id"])}</span>'
            f"<span>{e(x['b']['name'])} · {e(x['case'])}</span></h2>"
            f'<div class="pad"><p class="claim">{e(f.get("claim") or "")}</p>'
            f'<div class="vbig{one}">{figs}</div>'
            f'<p class="links"><a href="{e(pr["url"])}">{e(pr["url"].replace("https://github.com/", ""))}</a>'
            f"<span>{e(pr_state(pr))}, sent {e((pr.get('created_at') or '')[:10])}</span>"
            f'<a href="{root}{e(x["href"])}">the finding</a></p></div></div>'
        )
    content = "".join(items) or '<p class="pad sub">No PRs sent yet.</p>'
    body = f"""<header class="mast"><div class="instrument" aria-hidden="true">{MARK}</div><div class="wrap"><h1>Examples</h1>
<p>Before and after videos of the corrections sent upstream: \
the simulation as it is, and with the correction in the pull request.</p></div></header>
<div class="wrap page">{content}</div>"""
    return page("Examples", body, root, "examples")


def leaderboard_page(v: dict[str, Any], root: str) -> str:
    """v: rows [{rank, handle, href (GitHub profile, or None when the handle is not a plain GitHub user name), sent, merged,
    cases}], already sorted (merged, then sent, descending; then handle)."""
    rows = "".join(
        f'<tr><td class="n c-rk">{r["rank"]}</td>'
        f'<td class="c-u">{f"""<a href="{e(r["href"])}">@{e(r["handle"])}</a>""" if r.get("href") else e(r["handle"])}</td>'
        f'<td class="n">{r["sent"]:,}</td><td class="n{" mg" if r["merged"] else ""}">{r["merged"]:,}</td>'
        f'<td class="n">{r["cases"]:,}</td></tr>'
        for r in v["rows"]
    )
    table = (
        f'<div class="tw"><table class="lb"><thead><tr><th class="n">#</th><th>User</th>'
        f'<th class="n" title="Upstream pull requests sent">Sent</th><th class="n" title="Of those, merged upstream">Merged</th>'
        f'<th class="n" title="Simulations (cases) the pull requests correct">Cases</th></tr></thead>'
        f"<tbody>{rows}</tbody></table></div>"
        if v["rows"]
        else '<p class="pad sub lb-none">No PRs sent yet.</p>'
    )
    body = f"""<header class="mast"><div class="instrument" aria-hidden="true">{MARK}</div><div class="wrap"><h1>Leaderboard</h1>
<p>Upstream pull requests per GitHub user, \
from the runs recorded here; a PR closed without merging counts as sent.</p></div></header>
<div class="wrap page">{table}</div>"""
    return page("Leaderboard", body, root, "leaderboard")


def frameworks_page(v: dict[str, Any], root: str) -> str:
    """v: frameworks [{id, name, version, description, readme_href, phases [{name, actor, summary}], slots
    [{label, launched_by, does, suggested}], contract [(label, text)]}], contract_href.
    Compact: one framework is a header line, its phase line, and two collapsed details."""
    out = []
    for f in v["frameworks"]:
        loop = "".join(f"<li{' class=human' if p['actor'] == 'human' else ''}>{e(p['name'])}</li>" for p in f["phases"])
        sl = []
        for s in f["slots"]:
            sg = s.get("suggested") or {}
            sugg = " · ".join(x for x in (sg.get("cli"), sg.get("model")) if x) or "asked"
            sl.append(
                f"<tr><td>{e(s['label'])}</td><td>{'you' if s['launched_by'] == 'user' else 'the framework'}</td>"
                f'<td>{e(s["does"])}</td><td class="mono">{e(sugg)}</td></tr>'
            )
        ct = "".join(f"<dt>{e(k)}</dt><dd>{e(t)}</dd>" for k, t in f["contract"])
        out.append(f"""<article class="fwk"><div class="fwk-h"><h2>{e(f["name"])}</h2>\
<span class="mono sub">v{e(f["version"])}</span>
<a href="{e(f["readme_href"])}">README</a></div>
<ol class="phl" aria-label="{e(f["name"])} phases">{loop}</ol>
<div class="fwk-d"><details><summary>Contract</summary><dl class="kv">{ct}</dl></details>
<details><summary>Agent signature · {len(f["slots"])} slots</summary>\
<div class="tw"><table><thead><tr><th>Slot</th><th>Started by</th><th>What it does</th><th>Suggested</th></tr></thead>\
<tbody>{"".join(sl)}</tbody></table></div></details></div></article>""")
    body = f"""<header class="mast"><div class="instrument" aria-hidden="true">{MARK}</div><div class="wrap"><h1>Frameworks</h1>
<p>A framework takes one simulation from "suspected wrong" to "fixed upstream". Every framework must deliver, per finding,
an explanation file, before and after videos, and a human's verification before any upstream pull request. It asks
the user which coding agents to use, and at the end of a run it asks for improvements to itself.</p></div></header>
<div class="wrap page">{"".join(out)}
<div class="propose"><span>Have a different method? Frameworks are accepted by proposal and review.</span>\
<a class="btn" href="{e(v["contract_href"])}">The framework contract</a></div></div>"""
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
    if (navigator.clipboard && window.isSecureContext) \
navigator.clipboard.writeText(pre.textContent).then(function () {{ done("Copied"); }}, select);
    else select();
  }});
}})();</script>"""
