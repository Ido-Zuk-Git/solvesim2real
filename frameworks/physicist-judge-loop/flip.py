#!/usr/bin/env python3
"""flip.py --out DIR --fix F.diff --harmless H1.diff [--harmless H2.diff] --seeds 0-9: does correcting this change the overall
result?

Runs the scene as is, with the correction and with each harmless change, on the same seeds, and counts the seeds whose
result flips (success to failure, or failure to success; both count the same).  A correction matters only if it flips
clearly more results than a harmless change does: one-sided Fisher exact test, p < 0.05, and at least 3 flips.  A harmless
change moves the same parameters by an amount within their real uncertainty (about 5 %, one diff up and one down), so it
shows how easily this scene flips for no good reason.

  --seeds 0-9,12        the seeds; run again with more seeds to extend a result (finished runs are kept
                        while the scene, the simulator version and the diffs stay the same)
  --base B              passed to the run command (default: its own default, the current version)
  --scene LABEL=CMD     a scene to run, repeatable: CMD is a run command that takes --seed, --out, --diff and --no-log
                        (default: scene=$RUN of SCENE.md; add its variants here)
  --success EXPR        METRIC>=X or METRIC<=X on scene_metrics (default success>=1)
  --repeats N           runs per seed and side, the majority decides (default 1; `repeats` of pjl/config.json when
                        sim/version.json says the simulator is not deterministic)
  --jobs N              runs at once (default $PJL_SLOTS, else 1)

Writes DIR/flips.json and DIR/flips.md, and prints the one-line result.  Verdict: `flips`, `does not flip` (no more flips
than a harmless change, on at least 10 pairs), `unclear` (add seeds), `no effect` (the correction left every run
bit-identical: it edits something these scenes do not use, so it was not tested), `no control` (it flips results, but every
harmless change left every run bit-identical, e.g. 5 % on a limit that never binds: pass one that moves the same physical
quantity through another parameter; with several scenes, those without a control are not counted), `incomplete` (a run failed: `errors`).
Exit 0 with a verdict, 1 when incomplete, 2 on bad arguments.
"""
import argparse
import hashlib
import json
import math
import os
import re
import shlex
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent / "lib"))
from inputs import digest   # noqa: E402

MIN_PAIRS, MIN_FLIPS, ALPHA = 10, 3, 0.05


def parse_seeds(text):
    out = []
    for part in text.split(","):
        p = part.strip()
        if not p:
            continue
        a, sep, b = p.partition("-")
        lo, hi = int(a), int(b) if sep else int(a)
        if lo > hi:
            raise ValueError(f"empty seed range '{p}'")
        out += range(lo, hi + 1)
    if not out:
        raise ValueError("--seeds must not be empty")
    return sorted(set(out))


def parse_success(text):
    m = re.fullmatch(r"\s*([\w.]+)\s*(>=|<=)\s*(-?[\d.eE+-]+)\s*", text)
    if not m:
        raise ValueError(f"--success must look like METRIC>=X or METRIC<=X (got '{text}')")
    return m.group(1), m.group(2), float(m.group(3))


def fisher(f, n, g, m):
    """P(at least f of the flips fall on the fix side | f+g flips in n+m pairs), one-sided."""
    k, total = f + g, math.comb(n + m, f + g)
    return sum(math.comb(n, i) * math.comb(m, k - i) for i in range(f, min(n, k) + 1) if k - i <= m) / total


def decide(f, n, g, m):
    """-> (verdict, p): f flips in n pairs with the correction, g in m pairs with a harmless change."""
    if not n or not m:
        return "incomplete", None
    p = fisher(f, n, g, m)
    if f >= MIN_FLIPS and p < ALPHA:
        return "flips", p
    if n >= MIN_PAIRS and f / n <= g / m:
        return "does not flip", p
    return "unclear", p


def scene_md_run(ws):
    """$RUN as `## commands` of SCENE.md defines it."""
    f = ws / "SCENE.md"
    m = re.search(r'^RUN=(["\']?)(.+?)\1\s*(?:#.*)?$', f.read_text(encoding="utf-8"), re.M) if f.is_file() else None
    return m.group(2) if m else None


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest() if p else None


def finished(job):
    """The record of a run already made with the same command, diff, base, scene and simulator version, or None."""
    try:
        if json.loads((job["dir"] / "flip_key.json").read_text()) == job_key(job):
            return json.loads((job["dir"] / "run.json").read_text())
    except (OSError, ValueError):
        pass
    return None


def job_key(job):
    return {"cmd": job["cmd"], "diff_sha256": sha(job["diff"]), "inputs": job["inputs"]}


def run_one(job):
    """One run, or the finished one in its folder."""
    cmd, d, old = job["cmd"], job["dir"], finished(job)
    if old is not None:
        return old, None
    d.mkdir(parents=True, exist_ok=True)
    for f in ("flip_key.json", "run.json"):   # the key first: an unfinished run must never look finished
        (d / f).unlink(missing_ok=True)
    try:
        r = subprocess.run(cmd, text=True, capture_output=True)
    except OSError as e:
        return None, f"cannot start: {e}"
    if r.returncode or not (d / "run.json").is_file():
        return None, f"exit {r.returncode}: {(r.stderr or r.stdout).strip()[-300:]}"
    (d / "flip_key.json").write_text(json.dumps(job_key(job)))
    return json.loads((d / "run.json").read_text()), None


def summarise(results, harmless, inert=()):
    """results: {(scene, seed): {side: True/False/None}} -> the counts and the verdict (None = a run failed).
    inert: the (side, scene) whose every run has the state hash of the run as is.  A scene where the correction or every
    harmless change is inert proves nothing about it, so only the other scenes are compared."""
    def count(side, scenes):
        up = down = n = 0
        for (scene, _), r in results.items():
            if scene not in scenes or r.get("as_is") is None or r.get(side) is None:
                continue
            n += 1
            up += r[side] and not r["as_is"]
            down += r["as_is"] and not r[side]
        return {"pairs": n, "flips": up + down, "success_to_failure": down, "failure_to_success": up}
    scenes = list(dict.fromkeys(k[0] for k in results))
    live = {s: [h for h in harmless if (h, s) not in inert] for s in scenes}
    tested = [s for s in scenes if ("fix", s) not in inert]
    controlled = [s for s in tested if live[s]]
    bare = [s for s in tested if not live[s]]
    fix = count("fix", controlled or bare or scenes)
    harm = {h: count(h, [s for s in controlled if h in live[s]]) for h in harmless}
    g, m = sum(h["flips"] for h in harm.values()), sum(h["pairs"] for h in harm.values())
    if controlled:
        verdict, p = decide(fix["flips"], fix["pairs"], g, m)
        if verdict != "flips" and count("fix", bare)["flips"]:
            verdict = "no control"
    else:
        verdict, p = ("no control" if fix["flips"] else "does not flip" if fix["pairs"] >= MIN_PAIRS else "unclear"), None
    if any(v is None for r in results.values() for v in r.values()):
        verdict = "incomplete"
    elif not tested:
        verdict = "no effect"
    line = (f"{fix['flips']} of {fix['pairs']} results change ({fix['success_to_failure']} success to failure, "
            f"{fix['failure_to_success']} failure to success); a harmless change flips {g} of {m}: {verdict}")
    where = "" if len(scenes) == 1 else " in {}"
    line += "".join(f" ({h} changes nothing at all{where.format(s)}: not a control)" for s in tested or scenes for h in harmless if h not in live[s])
    if controlled and len(controlled) < len(scenes):
        line += "".join(f" (not counted: {s}, " + (f"no control, {count('fix', [s])['flips']} flips" if s in bare else "the correction does nothing there")
                        + ")" for s in scenes if s not in controlled)
    return {"verdict": verdict, "p": p, "line": line, "fix": fix, "harmless": harm}


def inert_sides(hashes):
    """The (side, scene) pairs whose non-empty, complete state hashes match `as_is`."""
    return [(s, c) for s, c in hashes if s != "as_is" and hashes[s, c] and None not in hashes[s, c]
            and hashes[s, c] == hashes.get(("as_is", c))]


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0], epilog=__doc__.split("\n\n", 1)[1],
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", required=True, type=Path)
    ap.add_argument("--fix", required=True, type=Path)
    ap.add_argument("--harmless", required=True, type=Path, action="append")
    ap.add_argument("--seeds", required=True)
    ap.add_argument("--base")
    ap.add_argument("--scene", action="append", default=[], metavar="LABEL=CMD")
    ap.add_argument("--success", default="success>=1")
    ap.add_argument("--repeats", type=int)
    ap.add_argument("--jobs", type=int, default=max(1, int(os.environ.get("PJL_SLOTS") or 1)))
    a = ap.parse_args()
    ws = Path.cwd()
    try:
        seeds, (metric, op, limit) = parse_seeds(a.seeds), parse_success(a.success)
        scenes = [s.split("=", 1) for s in a.scene] or [["scene", scene_md_run(ws)]]
        missing = [str(p) for p in [a.fix, *a.harmless] if not p.is_file()]
        if a.jobs < 1:
            raise ValueError(f"--jobs must be >= 1 (got {a.jobs})")
        if a.repeats is None:
            a.repeats = 1
            try:
                ver = json.loads((ws / (os.environ.get("PJL_VERSION") or "sim/version.json")).read_text())
            except (OSError, ValueError):
                ver = None
            if isinstance(ver, dict) and ver.get("deterministic") is False:
                try:
                    cfg = json.loads((ws / "pjl/config.json").read_text())
                except (OSError, ValueError):
                    cfg = {}
                raw = cfg.get("repeats", 5) if isinstance(cfg, dict) else 5
                try:
                    if isinstance(raw, bool):
                        raise TypeError
                    a.repeats = int(raw)
                except (TypeError, ValueError):
                    raise ValueError(f"pjl/config.json repeats must be >= 1 (got {raw!r})") from None
        if a.repeats < 1:
            raise ValueError(f"--repeats must be >= 1 (got {a.repeats})")
        if len({s[0] for s in scenes}) < len(scenes):
            raise ValueError("two scenes have the same label")
        if missing or not all(len(s) == 2 and s[1] for s in scenes):
            raise ValueError(f"no such diff: {', '.join(missing)}" if missing else "no run command: give --scene LABEL=CMD")
    except ValueError as e:
        print(f"flip.py: {e}", file=sys.stderr)
        return 2
    sides = {"as_is": None, "fix": a.fix, **{f"harmless{i}": h for i, h in enumerate(a.harmless, 1)}}
    inputs = digest(ws, [run for _, run in scenes], [a.base or "pjl/current.diff"])
    jobs = []
    for seed in seeds:
        for label, run in scenes:
            for side, diff in sides.items():
                for rep in range(a.repeats):
                    d = a.out / label / side / f"seed{seed}_{rep}"
                    cmd = [*shlex.split(run), "--seed", str(seed), "--out", str(d), "--no-log",
                           *(["--base", a.base] if a.base else []), *(["--diff", str(diff)] if diff else [])]
                    jobs.append({"key": (label, seed), "side": side, "dir": d, "diff": diff, "cmd": cmd,
                                 "inputs": inputs})
    for j in jobs:                                   # results of an earlier diff or command never show up in a partial count
        if (j["dir"] / "run.json").is_file() and not finished(j):
            (j["dir"] / "run.json").unlink()
    votes, errors, hashes = {}, [], {}
    with ThreadPoolExecutor(max(1, a.jobs)) as ex:
        for job, (rec, err) in zip(jobs, ex.map(run_one, jobs)):
            x = None if rec is None else rec.get("scene_metrics", {}).get(metric)
            if x is None:
                errors.append(f"{job['dir']}: {err or f'no scene metric {metric}'}")
            ok = None if x is None else (float(x) >= limit if op == ">=" else float(x) <= limit)
            hashes.setdefault((job["side"], job["key"][0]), []).append((rec or {}).get("state_hash"))
            votes.setdefault(job["key"], {}).setdefault(job["side"], []).append(ok)
    results = {k: {s: None if None in v else sum(v) * 2 > len(v) for s, v in r.items()} for k, r in votes.items()}
    inert = inert_sides(hashes)
    out = summarise(results, [s for s in sides if s.startswith("harmless")], inert)
    out.update(seeds=seeds, scenes=dict(scenes), success=a.success, repeats=a.repeats, base=a.base, errors=errors,
               diffs={s: {"file": str(d), "sha256": sha(d)} for s, d in sides.items() if d},
               results=[{"scene": k[0], "seed": k[1], **r} for k, r in results.items()])
    a.out.mkdir(parents=True, exist_ok=True)
    (a.out / "flips.json").write_text(json.dumps(out, indent=1))
    word = {True: "success", False: "failure", None: "error"}
    rows = [f"| {k[0]} | {k[1]} | " + " | ".join(word[r[s]] + ("" if s == "as_is" or r[s] == r["as_is"] else " (flip)") for s in sides) +
            " |" for k, r in results.items()]
    (a.out / "flips.md").write_text("\n".join([out["line"], "", "| scene | seed | " + " | ".join(sides) + " |",
                                               "|---" * (len(sides) + 2) + "|", *rows, *(f"- error: {e}" for e in errors)]) + "\n")
    print(out["line"])
    return 1 if out["verdict"] == "incomplete" else 0


if __name__ == "__main__":
    sys.exit(main())
