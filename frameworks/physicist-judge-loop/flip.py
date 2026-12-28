#!/usr/bin/env python3
"""flip.py --out DIR --fix F.diff --harmless H1.diff [--harmless H2.diff] --seeds 0-9: does correcting this change the overall
result?
flip.py --out DIR --push NAME=P.diff [--push ...] --seeds 0-9: which of these changes decide the result at all?

With --fix it runs the scene as is, with the correction and with each harmless change, on the same seeds, and counts the seeds
whose result flips (success to failure, or failure to success; both count the same).  A correction matters only if it flips
clearly more results than a harmless change does: one-sided Fisher exact test, p < 0.05, and at least 3 flips.  A harmless
change moves the same parameters by an amount within their real uncertainty (about 5 %, one diff up and one down), so it
shows how easily this scene flips for no good reason.

  --seeds 0-9,12        the seeds.  With --fix it looks after every 10 pairs per scene and stops as soon as the answer is `flips`
                        at the stricter p < 0.005 (false alarms stay under 5 %), or, before any harmless run, when the
                        correction left the first 10 pairs of every scene bit-identical (`no effect`); --all runs every seed
  --push NAME=P.diff    no verdict, only a count per change and the seeds it changed: the scene as is and with each change (to
                        compare corrections, or to search)
  --base B              passed to the run command (default: its own default, the current version)
  --scene LABEL=CMD     a scene to run, repeatable: CMD is a run command that takes --seed, --out, --diff and --no-log
                        (default: scene=$RUN of SCENE.md; add its variants here).  LABEL=CMD@0-6,9 gives it seeds of its own
                        instead of --seeds: one pooled verdict over variants whose unused seeds differ
  --success EXPR        METRIC>=X or METRIC<=X on scene_metrics (default success>=1)
  --repeats N           runs per seed and side, the majority decides (default 1; `repeats` of pjl/config.json when
                        sim/version.json says the simulator is not deterministic)
  --jobs N              runs at once (default $PJL_SLOTS, else 1)
  --fresh               make every run again: for a check of someone else's test.  Otherwise a run that any role has already
                        finished (same command, seed, diff, base, scene code and simulator version) is taken from
                        pjl/cache/runs/; the result says how many were

Run it from the workspace root.  The diffs are copied to DIR/inputs/ first and the copies are run, so they may be edited
meanwhile;
when the scene's code or the base changes during the test, the runs it touches are errors.
Writes DIR/flips.json and DIR/flips.md (--push: pushes.json, pushes.md), and prints the result.
Verdict: `flips`, `does not flip` (no more flips
than a harmless change, on at least 10 pairs), `unclear` (add seeds), `no effect` (the correction left every run
bit-identical: it edits something these scenes do not use, so it was not tested), `no control` (it flips results, but every
harmless change left every run bit-identical, e.g. 5 % on a limit that never binds: pass one that moves the same physical
quantity through another parameter; with several scenes, those without a control are not counted), `incomplete` (a run
failed: `errors`).
Exit 0 with a verdict, 1 when incomplete, 2 on bad arguments, or when another flip.py is writing to DIR.
"""

import argparse
import fcntl
import hashlib
import json
import math
import os
import re
import shlex
import shutil
import subprocess
import sys
import tempfile
from collections.abc import Collection, Iterable, Iterator
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent / "lib"))
from inputs import digest

MIN_PAIRS, MIN_FLIPS, ALPHA, ALPHA_EARLY = 10, 3, 0.05, 0.005
STORE = Path(__file__).resolve().parent / "cache" / "runs"
Results = dict[tuple[str, int], dict[str, bool | None]]  # {(scene, seed): {side: success, None = a run failed}}


def parse_seeds(text: str) -> list[int]:
    out: list[int] = []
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


def parse_scene(text: str, seeds: list[int] | None) -> tuple[str, str, list[int]]:
    """LABEL=CMD or LABEL=CMD@SEEDS -> (label, command, seeds)."""
    label, _, cmd = text.partition("=")
    m = re.fullmatch(r"(.*\S)\s*@([\d,\s-]+)", cmd)
    if m:
        cmd, seeds = m.group(1), parse_seeds(m.group(2))
    if not label or not cmd:
        raise ValueError(f"no run command in --scene '{text}': give LABEL=CMD")
    if seeds is None:
        raise ValueError(f"no seeds for scene {label}: give --seeds, or --scene {label}=CMD@0-9")
    return label, cmd, seeds


def rounds_of(seeds: dict[str, list[int]]) -> list[list[tuple[str, int]]]:
    """{scene: [seeds]} -> [[(scene, seed), ...]]: round i holds the i-th seed of every scene that has one."""
    return [[(s, v[i]) for s, v in seeds.items() if i < len(v)] for i in range(max(map(len, seeds.values())))]


def parse_success(text: str) -> tuple[str, str, float]:
    m = re.fullmatch(r"\s*([\w.]+)\s*(>=|<=)\s*(-?[\d.eE+-]+)\s*", text)
    if not m:
        raise ValueError(f"--success must look like METRIC>=X or METRIC<=X (got '{text}')")
    return m.group(1), m.group(2), float(m.group(3))


def fisher(f: int, n: int, g: int, m: int) -> float:
    """P(at least f of the flips fall on the fix side | f+g flips in n+m pairs), one-sided."""
    k, total = f + g, math.comb(n + m, f + g)
    return sum(math.comb(n, i) * math.comb(m, k - i) for i in range(f, min(n, k) + 1) if k - i <= m) / total


def decide(f: int, n: int, g: int, m: int) -> tuple[str, float | None]:
    """-> (verdict, p): f flips in n pairs with the correction, g in m pairs with a harmless change."""
    if not n or not m:
        return "incomplete", None
    p = fisher(f, n, g, m)
    if f >= MIN_FLIPS and p < ALPHA:
        return "flips", p
    if n >= MIN_PAIRS and f / n <= g / m:
        return "does not flip", p
    return "unclear", p


def scene_md_run(ws: Path) -> str | None:
    """$RUN as `## commands` of SCENE.md defines it."""
    f = ws / "SCENE.md"
    m = re.search(r'^RUN=(["\']?)(.+?)\1\s*(?:#.*)?$', f.read_text(encoding="utf-8"), re.M) if f.is_file() else None
    return m.group(2) if m else None


def sha(p: Path | None) -> str | None:
    return hashlib.sha256(Path(p).read_bytes()).hexdigest() if p else None


def job_key(job: dict[str, Any]) -> str:
    """What the run's result depends on: not its folder, nor the names of the diff and base files."""
    return hashlib.sha256(json.dumps([job["run"], job["seed"], job["rep"], sha(job["diff"]), job["inputs"]]).encode()).hexdigest()


def finished(key: str) -> dict[str, Any] | None:
    """The record of the same run made earlier by any role, or None."""
    try:
        rec: dict[str, Any] = json.loads((STORE / f"{key}.json").read_text())
        return rec
    except (OSError, ValueError):
        return None


def run_one(job: dict[str, Any]) -> tuple[dict[str, Any] | None, str | None]:
    """-> (record, None) or (None, error).  A run is kept only once it has ended well, on the inputs its key names."""
    key = job_key(job)
    d, old = job["dir"], None if job["fresh"] else finished(key)
    d.mkdir(parents=True, exist_ok=True)
    (d / "run.json").unlink(missing_ok=True)
    if old is not None:
        (d / "run.json").write_text(json.dumps(old))
        job["reused"] = True
        return old, None
    try:
        r = subprocess.run(job["cmd"], text=True, capture_output=True, check=False)
    except OSError as e:
        return None, f"cannot start: {e}"
    if r.returncode or not (d / "run.json").is_file():
        return None, f"exit {r.returncode}: {(r.stderr or r.stdout).strip()[-300:]}"
    if "now" in job and job["now"]() != job["inputs"]:
        return None, "the scene's code or the base changed during the test: run it again"
    rec = json.loads((d / "run.json").read_text())
    if "metric" in job and job["metric"] not in rec.get("scene_metrics", {}):
        return rec, None
    STORE.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=STORE, suffix=".tmp")
    with os.fdopen(fd, "w") as f:
        f.write(json.dumps(rec))
    Path(tmp).replace(STORE / f"{key}.json")
    return rec, None


def summarise(results: Results, harmless: list[str], inert: Collection[tuple[str, str]] = ()) -> dict[str, Any]:
    """results: {(scene, seed): {side: True/False/None}} -> the counts and the verdict (None = a run failed).
    inert: the (side, scene) whose every run has the state hash of the run as is.  A scene where the correction or every
    harmless change is inert proves nothing about it, so only the other scenes are compared."""

    def count(side: str, scenes: list[str]) -> dict[str, int]:
        up = down = n = 0
        for (scene, _), r in results.items():
            if scene not in scenes or r.get("as_is") is None or r.get(side) is None:
                continue
            n += 1
            up += bool(r[side] and not r["as_is"])
            down += bool(r["as_is"] and not r[side])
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
    line = (
        f"{fix['flips']} of {fix['pairs']} results change ({fix['success_to_failure']} success to failure, "
        f"{fix['failure_to_success']} failure to success); a harmless change flips {g} of {m}: {verdict}"
    )
    where = "" if len(scenes) == 1 else " in {}"
    line += "".join(
        f" ({h} changes nothing at all{where.format(s)}: not a control)"
        for s in tested or scenes
        for h in harmless
        if h not in live[s]
    )
    if controlled and len(controlled) < len(scenes):
        line += "".join(
            f" (not counted: {s}, "
            + (f"no control, {count('fix', [s])['flips']} flips" if s in bare else "the correction does nothing there")
            + ")"
            for s in scenes
            if s not in controlled
        )
    return {"verdict": verdict, "p": p, "line": line, "fix": fix, "harmless": harm}


def inert_sides(hashes: dict[tuple[str, str], list[str | None]]) -> list[tuple[str, str]]:
    """The (side, scene) pairs whose non-empty, complete state hashes match `as_is`."""
    return [
        (s, c)
        for s, c in hashes
        if s != "as_is" and hashes[s, c] and None not in hashes[s, c] and hashes[s, c] == hashes.get(("as_is", c))
    ]


def report_pushes(
    a: argparse.Namespace,
    sides: dict[str, Path | None],
    results: Results,
    inert: list[tuple[str, str]],
    errors: list[str],
    scenes: dict[str, str],
    kept: str,
) -> int:
    """One row per change: how many results it flips, and which way.  No verdict: a harmless control comes later, with --fix."""
    rows: list[dict[str, Any]] = []
    for name in [s for s in sides if s != "as_is"]:
        ran = {k: r for k, r in results.items() if r["as_is"] is not None and r[name] is not None}
        got = [(r["as_is"], r[name]) for r in ran.values()]
        changed = {c: sorted(seed for (s, seed), r in ran.items() if s == c and r["as_is"] != r[name]) for c in scenes}
        dead = [c for c in scenes if (name, c) in inert]
        rows.append(
            {
                "push": name,
                "diff": str(sides[name]),
                "pairs": len(got),
                "success_to_failure": sum(bool(x and not y) for x, y in got),
                "failure_to_success": sum(bool(y and not x) for x, y in got),
                "changed_seeds": {c: v for c, v in changed.items() if v},
                "changes_nothing_in": dead,
            }
        )
    good = sum(bool(r["as_is"]) for r in results.values())
    lines = [
        f"as is: {good} of {len(results)} succeed",
        "",
        "| push | pairs | success to failure | failure to success | changed seeds | |",
        "|---|---|---|---|---|---|",
    ]

    def seeds(r: dict[str, Any]) -> str:
        changed = r["changed_seeds"].items()
        return "; ".join((f"{c}: " if len(scenes) > 1 else "") + ", ".join(map(str, v)) for c, v in changed) or "none"

    lines += (
        [
            f"| {r['push']} | {r['pairs']} | {r['success_to_failure']} | {r['failure_to_success']} | {seeds(r)} | "
            + (
                f"changes nothing at all in {', '.join(r['changes_nothing_in'])}: not tested there"
                if r["changes_nothing_in"]
                else ""
            )
            + " |"
            for r in rows
        ]
        + [f"- error: {e}" for e in errors]
        + ["", kept]
    )
    (a.out / "pushes.json").write_text(
        json.dumps(
            {"as_is_successes": good, "pairs": len(results), "pushes": rows, "errors": errors, "scenes": scenes, "base": a.base},
            indent=1,
        )
    )
    (a.out / "pushes.md").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))
    return 1 if errors else 0


def main() -> int:  # noqa: C901
    ap = argparse.ArgumentParser(
        description=__doc__.split("\n\n")[0],
        epilog=__doc__.split("\n\n", 1)[1],
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    ap.add_argument("--out", required=True, type=Path)
    ap.add_argument("--fix", type=Path)
    ap.add_argument("--harmless", type=Path, action="append", default=[])
    ap.add_argument("--push", action="append", default=[], metavar="NAME=P.diff")
    ap.add_argument("--seeds")
    ap.add_argument("--base")
    ap.add_argument("--scene", action="append", default=[], metavar="LABEL=CMD")
    ap.add_argument("--success", default="success>=1")
    ap.add_argument("--repeats", type=int)
    ap.add_argument("--jobs", type=int, default=max(1, int(os.environ.get("PJL_SLOTS") or 1)))
    ap.add_argument("--all", action="store_true")
    ap.add_argument("--fresh", action="store_true")
    a = ap.parse_args()
    ws = Path.cwd()
    pushes = [p.partition("=")[::2] for p in a.push]
    try:
        seeds, (metric, op, limit) = None if a.seeds is None else parse_seeds(a.seeds), parse_success(a.success)
        if not a.scene and not scene_md_run(ws):
            raise ValueError("no run command: give --scene LABEL=CMD")
        parsed = [parse_scene(s, seeds) for s in a.scene or [f"scene={scene_md_run(ws)}"]]
        if bool(pushes) == bool(a.fix and a.harmless) or (pushes and (a.fix or a.harmless)):
            raise ValueError("give either --fix with --harmless, or --push")
        if len({n for n, _ in pushes} - {"", "as_is"}) < len(pushes):
            raise ValueError("each --push needs its own NAME=P.diff")
        missing = [str(p) for p in [a.fix, *a.harmless, *(Path(p) for _, p in pushes)] if p and not p.is_file()]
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
        if len({s[0] for s in parsed}) < len(parsed):
            raise ValueError("two scenes have the same label")
        if missing:
            raise ValueError(f"no such diff: {', '.join(missing)}")
        if not (ws / "pjl/flip.py").is_file() or not (ws / "pjl/flip.py").samefile(__file__):
            raise ValueError("run it from the workspace root, as python3 pjl/flip.py")
    except ValueError as e:
        print(f"flip.py: {e}", file=sys.stderr)
        return 2
    seeds_of, scenes = {label: s for label, _, s in parsed}, [(label, cmd) for label, cmd, _ in parsed]
    if not pushes and sum(map(len, seeds_of.values())) < MIN_PAIRS:
        print(
            f"flip.py: warning: fewer than {MIN_PAIRS} pairs: `does not flip` is not possible, only `flips` or `unclear`",
            file=sys.stderr,
        )
    sides: dict[str, Path | None] = {
        "as_is": None,
        **({n: Path(p) for n, p in pushes} or {"fix": a.fix, **{f"harmless{i}": h for i, h in enumerate(a.harmless, 1)}}),
    }
    (a.out / "inputs").mkdir(parents=True, exist_ok=True)
    lock = (a.out / ".lock").open("a")  # held until this process ends
    try:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:
        print(f"flip.py: another flip.py is writing to {a.out}: give this test an --out of its own", file=sys.stderr)
        return 2

    def frozen(p: str | Path, name: str) -> Path:
        copy: Path = a.out / "inputs" / f"{name.replace('/', '_')}.diff"
        if not (copy.exists() and copy.samefile(p)):
            shutil.copyfile(p, copy)
        return copy

    given, sides = sides, {s: p and frozen(p, s) for s, p in sides.items()}
    base_arg = str(frozen(a.base, "_base")) if a.base and Path(a.base).is_file() else a.base
    base = Path(base_arg or "pjl/current.diff")

    def inputs_of(run: str) -> list[str]:
        return [digest(ws, [run]), hashlib.sha256(base.read_bytes() if base.is_file() else (a.base or "").encode()).hexdigest()]

    inputs = {label: inputs_of(run) for label, run in scenes}

    def jobs_of(pairs: Iterable[tuple[str, int]]) -> Iterator[dict[str, Any]]:
        for label, seed in pairs:
            for side, diff in sides.items():
                for rep in range(a.repeats):
                    run, d = shlex.split(dict(scenes)[label]), a.out / label / side / f"seed{seed}_{rep}"
                    yield {
                        "key": (label, seed),
                        "side": side,
                        "dir": d,
                        "diff": diff,
                        "run": run,
                        "seed": seed,
                        "rep": rep,
                        "inputs": inputs[label],
                        "now": lambda r=dict(scenes)[label]: inputs_of(r),
                        "metric": metric,
                        "fresh": a.fresh,
                        "cmd": [
                            *run,
                            "--seed",
                            str(seed),
                            "--out",
                            str(d),
                            "--no-log",
                            *(["--base", base_arg] if a.base else []),
                            *(["--diff", str(diff)] if diff else []),
                        ],
                    }

    votes: dict[tuple[str, int], dict[str, list[bool | None]]] = {}
    errors: list[str] = []
    hashes: dict[tuple[str, str], list[str | None]] = {}
    made = reused = 0

    def tally() -> tuple[Results, list[tuple[str, str]]]:
        res = {k: {s: None if None in v else sum(map(bool, v)) * 2 > len(v) for s, v in r.items()} for k, r in votes.items()}
        return res, inert_sides(hashes)

    rounds, done, early = rounds_of(seeds_of), 0, False
    for job in jobs_of(
        k for r in rounds for k in r
    ):  # a run of an earlier test in this folder must not look like one of this test
        (job["dir"] / "run.json").unlink(missing_ok=True)
    harmless = [s for s in sides if s.startswith("harmless")] if not pushes else []
    results, inert = tally()
    with ThreadPoolExecutor(a.jobs) as ex:

        def do(jobs: list[dict[str, Any]]) -> None:
            nonlocal made, reused
            for job, (rec, err) in zip(jobs, ex.map(run_one, jobs), strict=False):
                x = None if rec is None else rec.get("scene_metrics", {}).get(metric)
                if x is None:
                    errors.append(f"{job['dir']}: {err or f'no scene metric {metric}'}")
                ok = None if x is None else (float(x) >= limit if op == ">=" else float(x) <= limit)
                hashes.setdefault((job["side"], job["key"][0]), []).append((rec or {}).get("state_hash"))
                votes.setdefault(job["key"], {}).setdefault(job["side"], []).append(ok)
                made, reused = made + 1, reused + job.get("reused", False)

        while done < len(rounds) and not early:
            step = rounds[done:] if a.all or pushes else rounds[done : done + MIN_PAIRS]
            jobs = list(jobs_of(k for r in step for k in r))
            if not (a.all or pushes or done):  # when the correction changes nothing at all, the harmless runs are not needed
                do([j for j in jobs if j["side"] not in harmless])
                results, inert = tally()
                if all(("fix", s) in inert for s in seeds_of):
                    early = True
                    break
                jobs = [j for j in jobs if j["side"] in harmless]
            do(jobs)
            done += len(step)
            results, inert = tally()
            if done < len(rounds) and not pushes:
                now = summarise(results, harmless, inert)
                early = now["verdict"] == "flips" and now["p"] < ALPHA_EARLY
    a.out.mkdir(parents=True, exist_ok=True)
    kept = f"{reused} of {made} runs were taken from earlier tests" + (
        ": not an independent repeat (--fresh makes them again)" if reused else ""
    )
    if pushes:
        return report_pushes(a, given, results, inert, errors, dict(scenes), kept)
    out = summarise(results, harmless, inert)
    if out["verdict"] == "no effect":
        out["line"] = (
            f"the correction left all {out['fix']['pairs']} runs bit-identical: "
            "it edits something these scenes do not use: no effect" + (" (no harmless run was made)" if early else "")
        )
    out.update(
        stopped_early=early,
        seeds=sorted({k[1] for k in results}),
        scene_seeds={s: sorted(k[1] for k in results if k[0] == s) for s in seeds_of},
        scenes=dict(scenes),
        runs=made,
        reused=reused,
        success=a.success,
        repeats=a.repeats,
        base=a.base,
        errors=errors,
        diffs={s: {"file": str(given[s]), "sha256": sha(d)} for s, d in sides.items() if d},
        results=[{"scene": k[0], "seed": k[1], **r} for k, r in results.items()],
    )
    (a.out / "flips.json").write_text(json.dumps(out, indent=1))
    word = {True: "success", False: "failure", None: "error"}
    rows = [
        f"| {k[0]} | {k[1]} | "
        + " | ".join("not run" if s not in r else word[r[s]] + ("" if r[s] == r["as_is"] else " (flip)") for s in sides)
        + " |"
        for k, r in results.items()
    ]
    (a.out / "flips.md").write_text(
        "\n".join(
            [
                out["line"],
                "",
                "| scene | seed | " + " | ".join(sides) + " |",
                "|---" * (len(sides) + 2) + "|",
                *rows,
                *(f"- error: {e}" for e in errors),
                "",
                kept,
            ]
        )
        + "\n"
    )
    print(out["line"], kept, sep="\n")
    return 1 if out["verdict"] == "incomplete" else 0


if __name__ == "__main__":
    sys.exit(main())
