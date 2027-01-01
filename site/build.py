#!/usr/bin/env python3
"""Build the static website from registry/ into site/dist/ (stdlib only, no build dependencies).

    python3 site/build.py [--root DIR] [--out DIR] [--cname solvesim2real.com | --no-cname] [--repo-url URL]
                          [--claims FILE] [--single-file DIR [--page REL=NAME ...]]

Pages:
  index.html                          the animated hero (static/hero.js; driven by the PRs sent and merged per benchmark)
                                      and the Ledger table of all simulations (client-side filter over the inline case index)
  sim/<benchmark>/<case slug>.html    one page per simulation with a progress record: compact run summary, phase timeline
                                      and agent signature, and the visual findings (before/after videos and explanation) right
                                      below
  sim/<benchmark>/<case slug>/<run>/<finding>.html   standalone permalink per finding, in the order of the framework contract:
                                      before/after videos, the explanation file, human verification, correction, upstream PR
  examples/index.html                 the before/after videos of each finding sent upstream, first PR first (see examples())
  leaderboard/index.html              upstream PRs sent and merged per GitHub user (registry/progress/ only; see leaderboard())
  frameworks/index.html
The home page ends with the start prompt (START_PROMPT.md), section #correct.
Data: data/index.json (the Ledger), the hero's per-benchmark PR counts inline in index.html (#hero-data).  The site's
state of a case (STATES) is read from the registry's counters: a PR closed without merging counts as sent.  A case with
no progress record but an open "Claim: <benchmark> / <case>" issue (--claims, see load_claims()) counts as work started
and its Ledger row names who claimed it.  Contract files
(videos, pictures, diffs) are copied from contributions/ to files/, only of types a browser does not run (see
Site.copy()); a link to any other file goes to GitHub.  An explanation is shown only inside its simulation and finding
pages in a sandboxed frame (see Site.explanation()): a page of a contributor's own on this address could pass for one of
the project's.
Writes CNAME and .nojekyll.
All markup is in site/templates.py, all styling in site/static/style.css, all script in site/static/site.js (the table)
and site/static/hero.js (the home page hero).
"""

from __future__ import annotations

import argparse
import datetime
import json
import os
import re
import shutil
import sys
import time
import urllib.parse
from collections.abc import Iterable
from html import unescape
from pathlib import Path
from typing import Any

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / "tools"))
import ss2r_registry as R  # noqa: E402
import templates as T  # noqa: E402

STATES = ["not started", "work started", "PR sent", "PR merged"]  # the state of a case on the site, from its counters
REPO_URL = "https://github.com/Ido-Zuk-Git/solvesim2real"
GITHUB_USER = re.compile(r"^[A-Za-z0-9](?:[A-Za-z0-9-]{0,38})$")  # a plain GitHub user name (bots and others: no link)
START_PROMPT = HERE.parent / "START_PROMPT.md"  # the prompt to paste into a coding agent (home page, #correct)
CNAME = "solvesim2real.com"
AGENT_CODE = {"claude-code": "cc", "codex": "cx", "gemini-cli": "ge", "human": "hu"}
_REF_RE = re.compile(r"""((?<![\w-])(?:src|poster|href)\s*=\s*["'])([^"'#?]*)""", re.I)


EXPLANATION_CSP = (
    "default-src 'none'; img-src 'self' data:; media-src 'self' data:; style-src 'unsafe-inline'; "
    "font-src data:; base-uri 'none'; form-action 'none'"
)


def duration(s: float | None) -> str:
    if s is None:
        return ""
    s = float(s)
    return f"{s:.0f} s" if s < 90 else f"{s / 60:.0f} min" if s < 5400 else f"{s / 3600:.1f} h"


def agent_text(a: dict[str, Any] | None) -> str:
    return " · ".join(x for x in ((a or {}).get("cli"), (a or {}).get("model")) if x) or "–"


def bench_view(bid: str, b: dict[str, Any]) -> dict[str, Any]:
    return {
        "id": bid,
        "name": b.get("name") or bid,
        "url": b.get("url"),
        "repo": b.get("repo"),
        "paper": b.get("paper"),
        "year": b.get("year"),
        "simulator": b.get("simulator"),
        "engine": b.get("engine"),
        "license": b.get("license"),
        "engine_closed": b.get("engine_open_source") is False,
        "saturation": b.get("saturation") if isinstance(b.get("saturation"), dict) else None,
        "sim_short": short_label(b.get("simulator")),
        "engine_short": short_label(b.get("engine")),
        "notes": b.get("notes"),
        "robots": b.get("robots") or [],
        "website": b.get("website") or None,
    }


def short_label(x: object, limit: int = 38) -> str:
    """'robosuite 1.4.0 (pinned in ...)' -> 'robosuite 1.4.0': the text before the first bracket or semicolon."""
    t = re.split(r"\s*[(;]|\s+–\s+", str(x or ""))[0].strip().rstrip(",")
    return t if len(t) <= limit else t[: limit - 1].rstrip() + "…"


def case_state(rec: dict[str, Any] | None, cn: dict[str, Any] | None) -> str:
    """STATES from the registry's counters: a merged PR, else any PR sent (open, closed or not yet tracked), else a run."""
    if not rec or not cn or not cn["runs"]:
        return "not started"
    return "PR merged" if cn["prs_merged"] else "PR sent" if cn["prs"] else "work started"


CLAIM_TITLE = re.compile(r"^\s*Claim:\s*(?P<b>[^/]+?)\s*/\s*(?P<c>.+?)\s*$", re.I)  # the "Claim a simulation" issue title


def load_claims(path: Path | None, repo_url: str) -> list[dict[str, Any]]:
    """The open issues of this repository, as the GitHub REST API gives them (a JSON array, or one object per line:
    {number, title, html_url, user (login or {login}), state, pull_request}), reduced to the claims: open issues, not pull
    requests, titled "Claim: <benchmark> / <case>" by a plain GitHub user.  -> [{benchmark, case, title, user, url}]"""
    if not path:
        return []
    text = Path(path).read_text(encoding="utf-8").strip()
    if not text:
        return []
    items = json.loads(text) if text.startswith("[") else [json.loads(x) for x in text.splitlines() if x.strip()]
    out = []
    for it in sorted(items, key=lambda x: int(x.get("number") or 0)):  # oldest claim first
        user = it.get("user")
        user = user.get("login") if isinstance(user, dict) else user
        url = str(it.get("html_url") or "")
        m = CLAIM_TITLE.match(str(it.get("title") or ""))
        if (
            not m
            or it.get("pull_request")
            or (it.get("state") or "open") != "open"
            or not GITHUB_USER.match(str(user or ""))
            or not url.startswith(repo_url.rstrip("/") + "/issues/")
        ):
            continue
        out.append({"benchmark": m["b"], "case": m["c"], "title": it["title"], "user": user, "url": url})
    return out


def bench_order(items: Iterable[tuple[str, dict[str, Any]]]) -> list[tuple[str, dict[str, Any]]]:
    """Newest benchmark first (year, then name)."""
    return sorted(items, key=lambda kv: (-int(kv[1].get("year") or 0), str(kv[1].get("name") or kv[0]).lower()))


def visual_rank(item: dict[str, Any]) -> int:
    """Featured order for simulation-page visuals: merged PR, sent PR, verified finding, explanation, video only."""
    pr = item.get("pr") or {}
    if pr.get("state") == "merged":
        return 0
    if pr.get("url"):
        return 1
    if (item.get("hv") or {}).get("finding_real") is True:
        return 2
    if item.get("explanation_doc") or item.get("explanation_href"):
        return 3
    return 4


class Site:
    def __init__(self, root: Path, out: Path, repo_url: str, claims: list[dict[str, Any]] | None = None) -> None:
        self.root, self.out, self.repo_url = root, out, repo_url.rstrip("/")
        self.reg = R.Registry(root).load()
        self.claims: dict[tuple[str, str], list[list[str]]] = {}  # (benchmark, case id) -> [[user, issue url], ...]
        self.claims_unmatched: list[str] = []
        for c in claims or []:
            cases = {
                k: str(x.get("id")) for x in self.reg.cases(c["benchmark"]) for k in (str(x.get("id")), R.slug(str(x.get("id"))))
            }
            cid = cases.get(c["case"]) or cases.get(R.slug(c["case"]))
            if cid is None:
                self.claims_unmatched.append(c["title"])
            else:
                self.claims.setdefault((c["benchmark"], cid), []).append([c["user"], c["url"]])
        self.copied: set[str] = set()
        self.sent: list[dict[str, Any]] = []  # findings with an upstream PR, gathered by sim_pages() for examples()

    def write(self, rel: str, text: str) -> None:
        p = self.out / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text, encoding="utf-8")

    def framework(self, fid: str) -> dict[str, Any]:
        return self.reg.frameworks.get(fid) or {"id": fid, "name": fid, "phases": [], "agent_signature": []}

    # ---------------------------------------------------------------- contract files
    def own_file(self, link: str) -> bool:
        """A regular file inside contributions/: not missing, and no path or symbolic link (also of a folder above it) that
        leaves it."""
        src = self.root / link
        return link.startswith("contributions/") and src.is_file() and src.resolve() == self.root.resolve() / link

    def copy(self, link: str) -> bool:
        """Publish one contributed file under files/.  -> False when it is not served from here: not a file of
        contributions/, or a type a browser may run (HTML always: see explanation())."""
        link = os.path.normpath(link).replace(os.sep, "/")
        src = self.root / link
        if link in self.copied:
            return True
        if not self.own_file(link):
            return False
        kind = src.suffix.lower()
        dst = self.out / "files" / link
        if kind in R.PUBLISH_SUFFIXES or (kind == ".svg" and not R.check_svg(src)):
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src, dst)
        else:
            return False
        self.copied.add(link)
        return True

    def explanation(self, link: str | None, root: str) -> str | None:
        """The text of a finding's explanation, for the frame in its page (iframe srcdoc): it has no address of its own.
        Its media are copied to files/ and named from the page that holds the frame.  -> None when it is not shown here."""
        link = os.path.normpath(link or "").replace(os.sep, "/")
        if not link.lower().endswith((".html", ".htm")) or not self.own_file(link):
            return None
        doc = (self.root / link).read_text(encoding="utf-8-sig", errors="replace")
        if re.search(r"http-equiv", doc, re.I):  # a refresh is not covered by the policy
            return None
        base = Path(link).parent

        def ref(m: re.Match[str]) -> str:
            path = m[2]
            if not path:  # a place in the explanation itself; a bare "#x" would mean the page around the frame
                return m[1] + ("about:srcdoc" if m.string[m.end() : m.end() + 1] == "#" else "")
            if re.match(r"[a-zA-Z][\w+.-]*:|/", path):
                return m[0]
            return m[1] + (self.file_href(os.path.normpath(base / path).replace(os.sep, "/"), root) or path)

        def tag(m: re.Match[str]) -> str:
            t = _REF_RE.sub(ref, m[0])
            if (
                m[1].lower() == "a"
                and re.search(r"""(?<![\w-])href\s*=\s*["']https?:""", t, re.I)
                and not re.search(r"\btarget\s*=", t, re.I)
            ):
                t = t[:2] + ' target="_blank" rel="noopener"' + t[2:]  # other sites, GitHub too, refuse to open in a frame
            return t

        # the policy comes before anything of the file, so nothing in it can comment it out or precede it
        head = f'<!doctype html><meta charset="utf-8"><meta http-equiv="Content-Security-Policy" content="{EXPLANATION_CSP}">'
        return head + "\n" + R._TAG_RE.sub(tag, doc)  # noqa: SLF001  # a tag here is what the validator takes for one

    def file_href(self, link: str | None, root: str) -> str | None:
        """A record link -> an href: https URLs as they are; repository files copied to files/, or on GitHub when the site
        does not serve them."""
        if not link:
            return None
        if link.startswith("https://"):
            return link
        parts = Path(link).parts
        if parts[:1] != ("contributions",) or ".." in parts:  # tools/validate.py refuses these
            return None
        if (self.root / link).is_dir():
            return f"{self.repo_url}/tree/main/{urllib.parse.quote(link)}"
        if not self.copy(link):
            return f"{self.repo_url}/blob/main/{urllib.parse.quote(link)}" if (self.root / link).is_file() else None
        return f"{root}files/{link}"

    # ---------------------------------------------------------------- per record
    def strip(self, rec: dict[str, Any] | None) -> tuple[list[dict[str, Any]], str | None, str | None]:
        """The phase strip of the latest run: one cell per manifest phase, then PR and Merged."""
        runs = (rec or {}).get("runs") or []
        if not runs:
            return [], None, None
        run = runs[-1]
        fw = self.framework(run["framework"]["id"])
        last = R.last_phases(rec)
        out = []
        for p in fw.get("phases", []):
            ph = last.get(p["id"])
            st = (ph or {}).get("status")
            human = p.get("actor") == "human"
            cls = {"done": "h" if human else "d", "running": "r", "waiting": "w", "failed": "f", "blocked": "f"}.get(st or "", "")
            ag = (ph or {}).get("agent") or {}
            code = AGENT_CODE.get(ag.get("cli") or "", (ag.get("cli") or "")[:2]) if ph else ""
            out.append(
                {
                    "short": p.get("short") or p["name"][:1],
                    "cls": cls,
                    "code": code,
                    "title": f"{p['name']}: {st or 'not reached'}" + (f", {agent_text(ag)}" if ph else ""),
                }
            )
        prs = [f.get("upstream_pr") for f in run.get("findings", []) if f.get("upstream_pr")]
        merged = [p for p in prs if p.get("state") == "merged"]
        out.append({"short": "PR", "cls": "d" if prs else "", "code": "", "title": f"Upstream PR: {len(prs)} opened"})
        out.append({"short": "M", "cls": "d" if merged else "", "code": "", "title": f"Merged upstream: {len(merged)}"})
        return out, fw.get("name"), fw.get("id")

    def timeline(self, run: dict[str, Any], fw: dict[str, Any]) -> list[dict[str, Any]]:
        every: dict[str, list[dict[str, Any]]] = {}
        for ph in run.get("phases", []):
            every.setdefault(ph["phase"], []).append(ph)
        out = []
        for p in fw.get("phases", []):
            all_ = every.get(p["id"]) or []
            ph = all_[-1] if all_ else None
            st = (ph or {}).get("status")
            cls = {
                "done": "h" if p.get("actor") == "human" else "d",
                "running": "r",
                "waiting": "w",
                "failed": "f",
                "blocked": "f",
            }.get(st or "", "w")
            # a phase that ran more than once shows each outcome in order, and the total time
            vals = [str((x.get("outcome") or x.get("status")) if x.get("status") == "done" else x.get("status")) for x in all_]
            val = (" → ".join(vals) if vals else "not reached").replace("_", " ")
            secs: list[Any] = [x.get("duration_s") for x in all_]
            dur = duration(sum(secs)) if secs and None not in secs else ""  # no total when one run's time is unknown
            out.append(
                {
                    "label": p["name"],
                    "cls": cls,
                    "value": f"{val}{' · ' + dur if dur else ''}",
                    "agent": agent_text(ph.get("agent")) if ph else "–",
                }
            )
        prs = [f["upstream_pr"] for f in run.get("findings", []) if f.get("upstream_pr")]
        out.append(
            {
                "label": "Upstream PR",
                "cls": "d" if prs else "w",
                "value": f"{len(prs)} opened" if prs else "none yet",
                "agent": "–",
            }
        )
        merged = [p for p in prs if p.get("state") == "merged"]
        out.append({"label": "Merged", "cls": "d" if merged else "w", "value": str(len(merged)) if prs else "–", "agent": "–"})
        return out

    # ---------------------------------------------------------------- build
    def build(self) -> dict[str, Any]:
        t0 = time.monotonic()
        if self.out.exists():
            shutil.rmtree(self.out)
        (self.out / "static").mkdir(parents=True)
        for f in (HERE / "static").iterdir():
            shutil.copy2(f, self.out / "static" / f.name)
        T.set_built(datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d %H:%M UTC"), self.repo_url)
        states = STATES
        fws = sorted(self.reg.frameworks.items())
        fw_index = {fid: i for i, (fid, _) in enumerate(fws)}
        fw_legend = (
            " · ".join(f"{p.get('short') or p['name'][:1]} {p['name']}" for _, m in fws[:1] for p in m.get("phases", []))
            + " · PR upstream PR · M merged"
        )
        idx: dict[str, Any] = {
            "states": states,
            "benchmarks": [],
            "suites": [],
            "frameworks": [[fid, m["name"]] for fid, m in fws],
            "rows": [],
            "detail": {},
            "claims": {},
        }
        n_claimed = 0
        suite_i: dict[str, int] = {}
        counts = dict.fromkeys(states, 0)
        totals = {
            "simulations": 0,
            "benchmarks": 0,
            "findings": 0,
            "verified": 0,
            "prs": 0,
            "prs_merged": 0,
            "cases_pr": 0,
            "cases_verified": 0,
        }
        hero, bench_rows = [], []
        bstats = {"benchmarks": 0, "started": 0, "verified": 0, "merged": 0}
        order = bench_order(self.reg.benchmarks.items())
        for bi, (bid, b) in enumerate(order):
            bv = bench_view(bid, b)
            idx["benchmarks"].append([bid, bv["name"], bv["engine_short"], 1 if bv["engine_closed"] else 0, bv["website"]])
            seen, rows, bcount, bver, bsent, bmerged = set(), [], dict.fromkeys(states, 0), 0, 0, 0
            for c in b.get("cases") or []:
                cid = str(c.get("id"))
                if cid in seen:
                    continue
                seen.add(cid)
                rec = self.reg.progress.get((bid, cid))
                cn = R.counters(rec) if rec else None
                st = case_state(rec, cn)
                claim = self.claims.get((bid, cid)) if st == "not started" else None  # a record, once there, says more
                if claim:
                    st = "work started"
                    n_claimed += 1
                bcount[st] += 1
                n = None
                if cn:
                    n = {k: cn[k] for k in ("findings", "verified", "prs", "prs_merged")}
                    for k in ("findings", "verified", "prs", "prs_merged"):
                        totals[k] += cn[k]
                    totals["cases_pr"] += cn["prs"] > 0
                    totals["cases_verified"] += cn["verified"] > 0
                    bver += cn["verified"]
                    bsent += cn["prs"]  # a PR once per URL; closed without merging = sent
                    bmerged += cn["prs_merged"]
                strip, fw_name, fw_id = self.strip(rec)
                href = f"sim/{bid}/{R.slug(cid)}.html" if rec else None
                rows.append(
                    {
                        "case": cid,
                        "description": c.get("description") or c.get("name"),
                        "suite": c.get("suite"),
                        "engine": bv["engine_short"],
                        "b": bv,
                        "state": st,
                        "href": href,
                        "anchor": "c-" + R.slug(cid),
                        "strip": strip,
                        "fw_name": fw_name,
                        "n": n,
                        "rec": rec,
                    }
                )
                s = str(c.get("suite") or "")
                if s not in suite_i:
                    suite_i[s] = len(idx["suites"])
                    idx["suites"].append(s)
                ri = len(idx["rows"])
                idx["rows"].append([bi, cid, suite_i[s], states.index(st), 1 if rec else 0])
                if claim:
                    idx["claims"][ri] = claim
                if rec and n:
                    idx["detail"][ri] = {
                        "fw": fw_index.get(fw_id or ""),
                        "strip": [[p["short"], p["cls"], p["code"], p["title"]] for p in strip],
                        "n": [n["findings"], n["verified"], n["prs"], n["prs_merged"]],
                    }
            for s in states:
                counts[s] += bcount[s]
            totals["simulations"] += len(rows)
            totals["benchmarks"] += 1
            for r in rows:
                if r["rec"]:
                    self.sim_pages(bid, bv, r)
            cl = [bcount[s] for s in states]
            hero.append({"name": bv["name"], "n": len(rows), "sent": bsent, "merged": bmerged})
            started = len(rows) - bcount["not started"]
            bstats["benchmarks"] += 1
            bstats["started"] += started > 0
            bstats["verified"] += bver > 0
            bstats["merged"] += bcount["PR merged"] > 0
            common = {
                "id": bid,
                "name": bv["name"],
                "website": bv["website"],
                "year": b.get("year"),
                "sim": bv["sim_short"],
                "sim_full": str(b.get("simulator") or ""),
                "engine": bv["engine_short"],
                "engine_full": str(b.get("engine") or ""),
                "n": len(rows),
                "counts": cl,
                "b": bv,
            }
            bench_rows.append({**common, "i": bi, "progress": started / max(1, len(rows)), "saturation": bv["saturation"]})
        index_json = json.dumps(idx, separators=(",", ":"), ensure_ascii=False)
        self.write("data/index.json", index_json)
        self.write(
            "index.html",
            T.home(
                {
                    "states": states,
                    "counts": counts,
                    "totals": totals,
                    "bstats": bstats,
                    "hero": hero,
                    "bench_rows": bench_rows,
                    "frameworks": [{"id": fid, "name": m["name"]} for fid, m in fws],
                    "index_json": index_json,
                    "fw_legend": fw_legend,
                    "prompt": self.start_prompt(),
                },
                "",
            ),
        )
        self.write("examples/index.html", T.examples_page({"examples": self.examples("../")}, "../"))
        self.write("leaderboard/index.html", T.leaderboard_page({"rows": self.leaderboard()}, "../"))
        self.write(
            "frameworks/index.html",
            T.frameworks_page(
                {
                    "frameworks": [self.fw_view(fid, m) for fid, m in fws],
                    "contract_href": f"{self.repo_url}/blob/main/frameworks/README.md",
                },
                "../",
            ),
        )
        (self.out / ".nojekyll").write_text("")
        files = [p for p in self.out.rglob("*") if p.is_file()]
        return {
            "seconds": round(time.monotonic() - t0, 2),
            "files": len(files),
            "bytes": sum(p.stat().st_size for p in files),
            "simulations": totals["simulations"],
            "states": counts,
            "index_bytes": (self.out / "data/index.json").stat().st_size,
            "home_bytes": (self.out / "index.html").stat().st_size,
            "benchmarks": bstats,
            "prs": {"sent": totals["prs"], "merged": totals["prs_merged"], "cases": totals["cases_pr"]},
            "claims": {"shown": n_claimed, "unmatched": self.claims_unmatched},
        }

    def examples(self, root: str) -> list[dict[str, Any]]:
        """The findings sent upstream that have before/after videos, oldest PR first (upstream_pr.created_at), each PR
        once.  -> [{b, case, f, href (finding page), pr, videos [{label, href}]}]"""
        out, seen = [], set()
        for x in sorted(self.sent, key=lambda x: x["f"]["upstream_pr"].get("created_at") or "9999"):
            pr, vids = x["f"]["upstream_pr"], x["f"].get("videos") or {}
            if pr["url"] in seen:
                continue
            if vids.get("side_by_side"):
                pairs = [("side_by_side", "before (left) | after (right)")]
            else:
                pairs = [("before", "before"), ("after", "after")]
            videos = [{"label": lbl, "href": h} for k, lbl in pairs if (h := self.file_href(vids.get(k), root))]
            if videos:
                seen.add(pr["url"])
                out.append({**x, "pr": pr, "videos": videos})
        return out

    def leaderboard(self) -> list[dict[str, Any]]:
        """Upstream PRs per GitHub user, counted as the registry's counters count them: once per URL; merged when its
        state is "merged"; sent whatever its state (a PR closed without merging is sent, not merged).  A PR belongs to its
        recorded opener (upstream_pr.author, which tools/track_prs.py reads from GitHub), else to the finding's
        contributor, else to the run's.  -> [{rank, handle, href, sent, merged, cases}], sorted by merged, then sent
        (descending), then handle; equal (merged, sent) share a rank."""
        prs: dict[str, dict[str, Any]] = {}
        for (bid, cid), rec in sorted(self.reg.progress.items()):
            for run in rec.get("runs") or []:
                for f in run.get("findings") or []:
                    pr = f.get("upstream_pr") or {}
                    if not pr.get("url"):
                        continue
                    who = pr.get("author") or f.get("contributor") or run.get("contributor") or "(not recorded)"
                    x = prs.setdefault(pr["url"], {"cases": set(), "read": False})
                    if pr.get("author") or not x["read"]:  # what the tracker read is kept against a mention without it
                        x.update(who=who, state=pr.get("state"), read=bool(pr.get("author")))
                    x["cases"].add((bid, cid))
        users: dict[str, dict[str, Any]] = {}
        for x in prs.values():
            u = users.setdefault(x["who"], {"handle": x["who"], "sent": 0, "merged": 0, "cases": set()})
            u["sent"] += 1
            u["merged"] += x["state"] == "merged"
            u["cases"] |= x["cases"]
        rows = sorted(users.values(), key=lambda u: (-u["merged"], -u["sent"], u["handle"].lower()))
        for i, u in enumerate(rows):
            same = i and (rows[i - 1]["merged"], rows[i - 1]["sent"]) == (u["merged"], u["sent"])
            u["rank"] = rows[i - 1]["rank"] if same else i + 1
            u["cases"] = len(u["cases"])
            u["href"] = f"https://github.com/{u['handle']}" if GITHUB_USER.match(u["handle"]) else None
        return rows

    def start_prompt(self) -> str:
        """START_PROMPT.md, the one source of the start prompt, with this build's repository URL."""
        return START_PROMPT.read_text(encoding="utf-8").strip().replace(REPO_URL, self.repo_url)

    def ran_on(self, fid: str) -> list[str]:
        """The simulations a framework has been run on, from the progress records: ["robosuite Lift on MuJoCo", ...]."""
        out = []
        for (bid, cid), rec in sorted(self.reg.progress.items()):
            if not any((r.get("framework") or {}).get("id") == fid for r in rec.get("runs") or []):
                continue
            b = self.reg.benchmarks.get(bid) or {}
            c: dict[str, Any] = next((x for x in b.get("cases") or [] if str(x.get("id")) == str(cid)), {})
            out.append(
                f"{short_label(b.get('simulator') or bid)} {c.get('name') or cid} on {short_label(b.get('engine') or '?')}"
            )
        return out

    def fw_view(self, fid: str, m: dict[str, Any]) -> dict[str, Any]:
        c, imp = m.get("contract") or {}, m.get("improvement") or {}
        hv = c.get("human_verification") or {}
        names = {p["id"]: p["name"] for p in m.get("phases", [])}
        vids = (c.get("videos") or {}).get("made_with_correction") or {}
        contract = [
            ("finding", c.get("finding") or ""),
            ("explanation", (c.get("explanation") or {}).get("file") or ""),
            ("before / after video", ", ".join(vids.values())),
            (
                "human verification",
                f"{names.get(hv.get('finding'), '?')} (finding), {names.get(hv.get('correction'), '?')} (correction)",
            ),
            ("upstream PR", c.get("upstream_pr") or ""),
            ("improvements", imp.get("issue") or ""),
        ]
        return {
            "id": fid,
            "name": m["name"],
            "version": m["version"],
            "description": m["description"],
            "readme_href": f"{self.repo_url}/tree/main/frameworks/{fid}",
            "phases": [
                {"name": p["name"], "actor": p.get("actor", "agent"), "summary": p.get("summary", "")} for p in m["phases"]
            ],
            "slots": m.get("agent_signature", []),
            "contract": contract,
            "agnostic": m.get("simulator_agnostic") is True,
            "ran_on": self.ran_on(fid),
        }

    def _finding_videos(self, f: dict[str, Any], root: str) -> tuple[list[dict[str, str]], str]:
        """Resolve a finding's before/after videos and video note relative to `root`."""
        vids = f.get("videos") or {}
        made = vids.get("made_with")
        label_after = "with the correction" if made == "correction" else "with a demo correction (provisional)"
        videos: list[dict[str, str]] = []
        if vids.get("side_by_side"):
            h = self.file_href(vids["side_by_side"], root)
            if h:
                videos.append({"label": f"as is (left) | {label_after} (right)", "href": h})
        else:
            for k, lbl in (("before", "as is"), ("after", label_after)):
                h = self.file_href(vids.get(k), root)
                if h:
                    videos.append({"label": lbl, "href": h})
        note = vids.get("note") or ""
        if any(note.strip().lower() == x["label"].lower() for x in videos) or (
            made == "correction" and note.lower().startswith("as is")
        ):
            note = ""
        if made == "demo":
            note = (
                note + " " if note else ""
            ) + "Made with the framework's demo correction, not yet with the correction sent upstream."
        return videos, note

    def _finding_view(
        self,
        bv: dict[str, Any],
        case: dict[str, Any],
        sim_href: str,
        run: dict[str, Any],
        f: dict[str, Any],
        fhref: str,
        root: str,
    ) -> dict[str, Any]:
        """Build the template context for one finding, with every local asset resolved against `root`."""
        videos, note = self._finding_videos(f, root)
        ex = f.get("explanation")
        doc = self.explanation(ex, root)
        cor = dict(f.get("correction") or {})
        if cor:
            cor["diff_href"] = self.file_href(cor.get("diff"), root)
        return {
            "b": bv,
            "case": case,
            "sim_href": sim_href,
            "href": fhref,
            "run_id": run["id"],
            "f": f,
            "videos": videos,
            "video_note": note,
            "explanation_doc": doc,
            "explanation_href": self.file_href(ex, root),
            "hv": f.get("human_verification"),
            "correction": cor or None,
            "pr": f.get("upstream_pr"),
            "contributor": f.get("contributor"),
            "links": [{"label": x["label"], "href": self.file_href(x["href"], root)} for x in f.get("links") or []],
        }

    def sim_pages(self, bid: str, bv: dict[str, Any], row: dict[str, Any]) -> None:
        rec, root = row["rec"], "../../"
        case = {"id": row["case"], "description": row["description"]}
        sim_href = f"sim/{bid}/{R.slug(row['case'])}.html"
        runs = []
        visual_entries: list[tuple[str, int, dict[str, Any]]] = []
        for run_idx, run in enumerate(rec["runs"]):
            fw = self.framework(run["framework"]["id"])
            sim = dict(run.get("simulator") or {})
            if sim.get("repo", "").startswith("https://github.com/") and sim.get("commit"):
                sim["commit_href"] = f"{sim['repo'].rstrip('/')}/commit/{sim['commit']}"
            slots = []
            for s in fw.get("agent_signature", []):
                sl = (run.get("agents") or {}).get(s["id"]) or {"status": "not_run_yet"}
                slots.append(
                    {
                        "label": s["label"],
                        "launched_by": s["launched_by"],
                        "status": sl.get("status"),
                        "cli": sl.get("cli"),
                        "model": sl.get("model"),
                        "tested": sl.get("tested_template"),
                    }
                )
            run_stamp = str(run.get("updated") or run.get("started") or "")
            finds = []
            for f in run.get("findings", []):
                fhref = f"sim/{bid}/{R.slug(row['case'])}/{run['id']}/{f['id']}.html"
                has_visual = False
                if not T.examined(f) and (f.get("videos") or f.get("explanation")):
                    fv = self._finding_view(bv, case, sim_href, run, f, fhref, root)
                    if fv["videos"] or fv["explanation_doc"] or fv["explanation_href"]:
                        visual_entries.append((run_stamp, run_idx, fv))
                        has_visual = True
                finds.append(
                    {
                        **f,
                        "href": fhref,
                        "hv": f.get("human_verification"),
                        "pr": f.get("upstream_pr"),
                        "has_visual": has_visual,
                    }
                )
                self.finding_page(bv, case, sim_href, run, f, fhref)
                if (f.get("upstream_pr") or {}).get("url"):
                    self.sent.append({"b": bv, "case": row["case"], "f": f, "href": fhref})
            runs.append(
                {
                    "id": run["id"],
                    "framework": {
                        "name": fw["name"],
                        "version": run["framework"]["version"],
                        "commit": run["framework"].get("commit"),
                    },
                    "contributor": run.get("contributor"),
                    "status": run.get("status"),
                    "started": run.get("started"),
                    "updated": run.get("updated"),
                    "simulator": sim or None,
                    "timeline": self.timeline(run, fw),
                    "slots": slots,
                    "findings": finds,
                    "candidates": run.get("candidates") or [],
                    "results_href": f"{self.repo_url}/tree/main/{run['results_dir']}" if run.get("results_dir") else None,
                    "note": run.get("note"),
                }
            )
        # Newest run wins a tie within the same rank (later run index breaks equal timestamps);
        # within one run, keep round/chronological order (e.g. R01 before R02).
        visual_entries.sort(key=lambda x: (x[0], x[1]), reverse=True)
        visual_entries.sort(key=lambda x: visual_rank(x[2]))
        visuals = [fv for _, _, fv in visual_entries]
        self.write(
            sim_href,
            T.simulation_page(
                {
                    "b": bv,
                    "case": case,
                    "state": row["state"],
                    "scene": rec.get("scene"),
                    "counters": R.counters(rec),
                    "runs": runs,
                    "visuals": visuals,
                },
                root,
            ),
        )

    def finding_page(
        self, bv: dict[str, Any], case: dict[str, Any], sim_href: str, run: dict[str, Any], f: dict[str, Any], fhref: str
    ) -> None:
        root = "../" * fhref.count("/")
        view = self._finding_view(bv, case, sim_href, run, f, fhref, root)
        ex = f.get("explanation")
        if ex and view["explanation_doc"] is not None:  # where the explanation used to be: shared links still lead somewhere
            up = "../" * len(Path("files", ex).parent.parts)
            self.write(f"files/{os.path.normpath(ex)}", T.moved_page(up + urllib.parse.quote(fhref)))
        self.write(fhref, T.finding_page(view, root))


def single_file(out: Path, rel: str, dest: Path) -> int:
    """Inline scripts, styles and local media. Keep same-page anchors and mark other local links as inactive."""
    import base64
    import mimetypes

    page = out / rel
    html = page.read_text(encoding="utf-8")
    here = page.parent
    css = (out / "static/style.css").read_text(encoding="utf-8")
    html = re.sub(r'<link rel="stylesheet" href="[^"]*static/style\.css">', lambda _m: f"<style>{css}</style>", html)

    def script(_m: re.Match[str]) -> str:
        js = (out / "static/site.js").read_text(encoding="utf-8").replace("</script", "<\\/script")
        return f'<script data-root="">window.__SS2R_SINGLE__=true;\n{js}</script>'

    def hero_script(_m: re.Match[str]) -> str:
        return "<script>" + (out / "static/hero.js").read_text(encoding="utf-8").replace("</script", "<\\/script") + "</script>"

    def data_uri(target: Path) -> str:
        mt = mimetypes.guess_type(target.name)[0] or "application/octet-stream"
        return f"data:{mt};base64,{base64.b64encode(target.read_bytes()).decode()}"

    def media(m: re.Match[str]) -> str:
        attr, ref = m.group(1), m.group(2)
        target = (here / ref).resolve()
        if ("/files/" in ref or ref.startswith("files/")) and target.is_file():
            return f'{attr}="{data_uri(target)}"'
        return m.group(0)

    html = re.sub(r'\b(src)="([^"#:]+)"', media, html)
    html = re.sub(
        r'\bsrcdoc="([^"]*)"',
        lambda m: 'srcdoc="' + T.e(re.sub(r'\b(src|poster)="([^"#:]+)"', media, unescape(m[1]))) + '"',
        html,
    )  # an explanation in its frame

    def anchor(m: re.Match[str]) -> str:
        tag = m.group(0)
        if "data-fpanel=" in tag:
            return re.sub(r'href="[^"]*"', 'href="#"', tag, count=1)

        def sub_href(hm: re.Match[str]) -> str:
            ref = hm.group(1)
            if re.match(r"^(?:[a-zA-Z][\w+.-]*:|//|#)", ref):
                return hm.group(0)
            path, _, frag = ref.partition("#")
            if (here / path).resolve() == page.resolve():
                return f'href="#{frag}"' if frag else 'href="#"'
            return f'data-href="{ref}" title="Not part of this preview"'

        return re.sub(r'href="([^"]*)"', sub_href, tag, count=1)

    html = re.sub(r"<a\b[^>]*>", anchor, html)
    html = re.sub(r'<script src="[^"]*static/site\.js"[^>]*></script>', script, html)  # after the links: the script has its own
    html = re.sub(r'<script src="[^"]*static/hero\.js"[^>]*></script>', hero_script, html)
    html = html.replace(
        "<body>",
        '<body><div class="preview-note">Preview of one page of solvesim2real.com; links to other pages are inactive.</div>',
        1,
    )
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(html, encoding="utf-8")
    return dest.stat().st_size


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(
        description=__doc__.split("\n\n")[0],
        epilog=__doc__.split("\n\n", 1)[1],
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    ap.add_argument("--root", type=Path, default=HERE.parent, help="repository root (registry/, frameworks/, contributions/)")
    ap.add_argument("--out", type=Path, default=HERE / "dist")
    ap.add_argument("--cname", default=CNAME, help=f"custom domain written to CNAME (default {CNAME})")
    ap.add_argument("--no-cname", action="store_true", help="write no CNAME (e.g. a preview build)")
    ap.add_argument("--repo-url", default=REPO_URL)
    ap.add_argument(
        "--claims",
        type=Path,
        metavar="FILE",
        help="this repository's open issues from the GitHub API (JSON array or lines): claimed cases count as started",
    )
    ap.add_argument(
        "--single-file",
        metavar="DIR",
        type=Path,
        help="also write self-contained copies of pages (no network, no other files) to DIR: home.html, plus --page",
    )
    ap.add_argument(
        "--page",
        action="append",
        default=[],
        metavar="REL=NAME",
        help="with --single-file: another built page, e.g. sim/robosuite/lift.html=lift.html",
    )
    a = ap.parse_args(argv)
    s = Site(a.root.resolve(), a.out.resolve(), a.repo_url, load_claims(a.claims, a.repo_url))
    stats = s.build()
    if not a.no_cname:
        (s.out / "CNAME").write_text(a.cname.strip() + "\n")
    if a.single_file:
        pages = [("index.html", "home.html")] + [tuple(x.split("=", 1)) for x in a.page]
        stats["single_files"] = {name: single_file(s.out, rel, a.single_file / name) for rel, name in pages}
    print(json.dumps({"out": str(s.out), **stats}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
