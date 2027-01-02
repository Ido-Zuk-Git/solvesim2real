#!/usr/bin/env python3
"""cost.py --out DIR --fix F.diff --env LABEL=CMD [--env LABEL=CMD ...]: does the fix keep the run time within the limit?

Times every environment without and with the fix in alternating pairs, and stops as soon as the answer is clear.

  CMD   a command with these placeholders: {fix} (empty without the fix, `--diff F.diff` with it), {side} (`without` or
        `with`, for a script of your own that picks the export), {seed}, {out} (a folder for this run).  Its last JSON
        line on stdout, or {out}/run.json, gives wall_s and peak_rss_mb; without them the whole command is timed.
        When it also gives `steps` (how many simulation steps it timed) and the two sides differ, cost.py stops: an episode that
        ends at another step with the fix is not a time saved.  It runs without a shell: write
        `env CAP=6G pjl/capped.sh ...` for a variable.
  --limit PCT      default: runtime_limit_pct of pjl/config.json (5)
  --seeds N        the first N seeds in turn (default: cost_seeds of pjl/config.json)
  --warmup N       untimed pairs per environment first, so that compiling kernels is not timed (default 1 when `device` of
                   sim/version.json is not cpu or `engine_in_export` is true, else 0)
  --max-runs N     stop here at the latest (default 400)
  --fresh          ignore prior cached pairs in DIR/pairs.jsonl and time every pair anew

The rule.  One pair per environment per round.  From round 3 and 10 pairs on, the 98 % interval of the median time ratio
over all environments together decides: below the limit `pass`, above it `fail`.  An environment whose own median looks
slow (above half the limit) then gets at least 10 and up to 40 pairs of its own: if its own interval lies above the
limit the result is `fail`, however fast the others are; if it stays open it is listed under `open`.  Where every pair
gave the same `state_hash` with and without the fix it stops at 10 pairs: the simulated work is the same, so what stays
unclear is noise (a check that the fix adds at every step still counts, and still fails when it is clearly slow).
Run it alone: no other heavy job, or the times mean nothing.  On a noisy machine it can take 40 minutes: start it in the
background, without a time limit.  Stopped early, the same call goes on where it was, unless the fix, the scene, the simulator
version or a file named in CMD changed.  Writes DIR/cost.json (every value) and DIR/cost.md, and prints
one line.  Exit 0 pass, 1 fail, 3 undecided (more runs, or a quieter machine; also when macOS holds the job at background
priority), 2 bad arguments or a run that failed.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import random
import shlex
import statistics as st
import subprocess
import sys
import tempfile
from collections.abc import Callable, Sequence
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent / "lib"))
from common import HELD_BACK, INCOMPLETE_RUN_STATUSES, companion_commits, held_back
from inputs import digest

MIN_PAIRS, MIN_ROUNDS, CONF, ENV_MAX = 10, 3, 0.98, 40


class _HeldBackError(Exception):
    """Raised when macOS drops the job to background priority mid-run."""


def interval(x: Sequence[float], conf: float = CONF, n_boot: int = 1500, seed: int = 0) -> tuple[float, float]:
    """Bootstrap interval of the median (seeded: the same data give the same answer)."""
    rng = random.Random(seed)  # noqa: S311  # statistics, no secret
    b = sorted(st.median(rng.choices(x, k=len(x))) for _ in range(n_boot))
    a = (1 - conf) / 2
    return b[int(a * n_boot)], b[int((1 - a) * n_boot) - 1]


def side_of(x: Sequence[float], limit: float) -> str | None:
    lo, hi = interval(x)
    return "pass" if hi < limit else "fail" if lo > limit else None


def pooled(x: dict[str, list[float]]) -> list[float]:
    """The rounds every environment has, so that one with extra pairs of its own does not count more than the others."""
    n = min(map(len, x.values()))
    return [r for v in x.values() for r in v[:n]]


def decide(
    envs: list[str],
    pair: Callable[[str, int], float],
    limit_pct: float,
    max_runs: int = 400,
    same: Callable[[str], bool] = lambda _env: False,
) -> tuple[str, dict[str, list[float]], list[str]]:
    """Run pair(env, i) -> log(time with / time without) until the rule decides -> (verdict, {env: [ratios]}, open).
    same(env): both sides computed bit-identical results there so far."""
    x: dict[str, list[float]]
    verdict: str | None
    still: list[str]
    limit, x, verdict, still = math.log(1 + limit_pct / 100), {e: [] for e in envs}, None, []

    def runs() -> int:
        return 2 * sum(map(len, x.values()))

    def slow() -> list[str]:
        return [e for e in envs if len(x[e]) >= MIN_PAIRS and side_of(x[e], limit) == "fail"]

    while verdict is None and runs() + 2 * len(envs) <= max_runs:
        for e in envs:
            x[e].append(pair(e, len(x[e])))
        if len(x[envs[0]]) >= MIN_ROUNDS and runs() >= 2 * MIN_PAIRS:
            verdict = side_of(pooled(x), limit)
            if slow():
                return "fail", x, slow()
    if verdict == "pass":
        for e in [e for e in envs if st.median(x[e]) > limit / 2]:  # looks slow: it needs its own answer
            while True:
                res = side_of(x[e], limit) if len(x[e]) >= MIN_PAIRS else None
                if res or len(x[e]) >= (MIN_PAIRS if same(e) else ENV_MAX) or runs() + 2 > max_runs:
                    break
                for _ in range(MIN_PAIRS - len(x[e]) if len(x[e]) < MIN_PAIRS else 5):
                    x[e].append(pair(e, len(x[e])))
            if res == "fail":
                return "fail", x, [e]
            if res is None:
                still.append(e)
    return verdict or "undecided", x, still


_RSS_WRAPPER = r"""
import json, os, sys, time
out, cmd = sys.argv[1], sys.argv[2:]
t0 = time.monotonic()
pid = os.fork()
if pid == 0:
    try:
        os.execvp(cmd[0], cmd)
    except OSError as e:
        with open(out, "w") as f:
            json.dump({"start_error": str(e)}, f)
        os._exit(127)
_, status, ru = os.wait4(pid, 0)
wall_s = time.monotonic() - t0
if os.WIFEXITED(status):
    rc = os.WEXITSTATUS(status)
elif os.WIFSIGNALED(status):
    rc = -os.WTERMSIG(status)
else:
    rc = status
res = {"returncode": rc, "wall_s": wall_s, "peak_rss_mb": ru.ru_maxrss / ((1 << 20) if sys.platform == "darwin" else (1 << 10))}
if rc == 127:
    try:
        with open(out) as f:
            err = json.load(f).get("start_error")
        if err is not None:
            res = {"start_error": err}
    except (OSError, ValueError):
        pass
with open(out, "w") as f:
    json.dump(res, f)
"""


def measure_child(cmd: list[str]) -> tuple[int, float, float, str, str]:
    """Run cmd -> (returncode, peak_rss_mb, wall_s, stdout, stderr), with this run's own peak RSS.

    A small wrapper process forks and execs cmd, then uses os.wait4 to get the rusage of that one child (ru_maxrss is
    the largest resident set of all waited children, so asking for it in cost.py itself would mix runs together).  The
    wrapper writes its result to a temporary file, so cmd's stdout and stderr pass through unchanged.  It also takes the
    time, from the fork to the end of cmd, so that starting the wrapper's own Python is not counted.
    """
    with tempfile.TemporaryDirectory(prefix="pjl-cost-") as td:
        result = Path(td) / "rusage.json"
        try:
            r = subprocess.run(
                [sys.executable, "-c", _RSS_WRAPPER, str(result), *cmd], text=True, capture_output=True, check=False
            )
        except OSError as e:
            raise RuntimeError(f"cannot start '{cmd[0]}': {e} (the command runs without a shell)") from None
        try:
            got = json.loads(result.read_text())
        except (OSError, ValueError):
            detail = r.stderr.strip()[-500:] or "measurement wrapper failed"
            raise RuntimeError(f"cannot start '{cmd[0]}': {detail} (the command runs without a shell)") from None
        if "start_error" in got:
            raise RuntimeError(f"cannot start '{cmd[0]}': {got['start_error']} (the command runs without a shell)")
        if r.returncode != 0:
            raise RuntimeError(f"measurement wrapper failed (exit {r.returncode}): {r.stderr.strip()[-500:]}")
        return got["returncode"], got["peak_rss_mb"], got["wall_s"], r.stdout, r.stderr


def one(cmd: list[str], out: Path) -> dict[str, Any]:
    """-> {wall_s, peak_rss_mb} of one run."""
    out.mkdir(parents=True, exist_ok=True)
    (out / "run.json").unlink(missing_ok=True)
    rc, peak_rss_mb, wall_s, stdout, stderr = measure_child(cmd)
    rec = {"wall_s": wall_s, "peak_rss_mb": peak_rss_mb, "measured_by": "cost.py (whole command; memory is this run's peak)"}
    if rc:
        raise RuntimeError(f"exit {rc}: {' '.join(cmd)}\n{(stderr or stdout).strip()[-500:]}")
    texts: list[tuple[bool, str]] = [(False, ln) for ln in reversed(stdout.splitlines()) if ln.lstrip().startswith("{")]
    if (out / "run.json").is_file():
        texts.append((True, (out / "run.json").read_text()))
    for from_run_json, t in texts:
        try:
            d = json.loads(t)
        except ValueError:
            continue
        if not isinstance(d, dict):
            continue
        status = d.get("status")
        if status in INCOMPLETE_RUN_STATUSES and (from_run_json or "wall_s" in d):
            raise RuntimeError(f"incomplete run ({status}): {' '.join(cmd)}")
        if "wall_s" in d:
            return {k: d.get(k) for k in ("wall_s", "peak_rss_mb", "state_hash", "steps")}
    return rec


def setting(path: str, key: str, default: object) -> object:
    try:
        return json.loads(Path(path).read_text()).get(key, default)
    except (OSError, ValueError):
        return default


def _pos_num(v: object) -> bool:
    return isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v) and v > 0


def _valid_pair(got: object) -> bool:
    return isinstance(got, dict) and all(
        isinstance(got.get(s), dict) and got[s].get("status") not in INCOMPLETE_RUN_STATUSES and _pos_num(got[s].get("wall_s"))
        for s in ("without", "with")
    )


def _pct(v: float) -> float:
    return 100 * (math.exp(v) - 1)


def cache_key(envs: dict[str, str], seeds: int, fix: Path, ws: Path | None = None) -> tuple[str, dict[str, dict[str, str]]]:
    """Cache key over envs, seeds, inputs digest, companion commits (sim/version.json), and fix diff."""
    base = Path.cwd() if ws is None else ws
    companions = companion_commits(base)
    payload = json.dumps([envs, seeds, digest(base, envs.values()), companions], sort_keys=True).encode()
    return hashlib.sha256(payload + fix.read_bytes()).hexdigest(), companions


def _subset_stats(ratios: Sequence[float]) -> dict[str, float]:
    med = _pct(st.median(ratios))
    lo, hi = interval(ratios) if len(ratios) > 1 else (float("nan"), float("nan"))
    return {"median_pct": round(med, 2), "ci_low_pct": round(_pct(lo), 2), "ci_high_pct": round(_pct(hi), 2)}


def _ratios_from_rows(envs: Sequence[str], rows: Sequence[dict[str, Any]]) -> dict[str, list[float]]:
    x: dict[str, list[float]] = {e: [] for e in envs}
    by_pair: dict[tuple[str, int], dict[str, float]] = {}
    for r in rows:
        if not r.get("held_back"):
            by_pair.setdefault((r["env"], r["pair"]), {})[r["side"]] = r["wall_s"]
    for e in envs:
        for (_, _i), sides in sorted((k, v) for k, v in by_pair.items() if k[0] == e):
            if "without" in sides and "with" in sides:
                x[e].append(math.log(sides["with"] / sides["without"]))
    return x


def _breakdown(envs: Sequence[str], x: dict[str, list[float]], identical: Sequence[str]) -> tuple[dict[str, Any], str | None]:
    active = [e for e in envs if e not in identical and x.get(e)]
    inactive = [e for e in envs if e in identical and x.get(e)]
    if not (active and inactive):
        return {}, None
    act_x = pooled({e: x[e] for e in active})
    inact_x = pooled({e: x[e] for e in inactive})
    if not (act_x and inact_x):
        return {}, None
    act_s, inact_s = _subset_stats(act_x), _subset_stats(inact_x)
    info = {"active": {"envs": active, **act_s}, "inactive": {"envs": inactive, **inact_s}}
    note = (
        f"active vs. inactive: active ({len(active)}: {', '.join(active)}) "
        f"{act_s['median_pct']:+.1f} % (98 % CI {act_s['ci_low_pct']:+.1f} to {act_s['ci_high_pct']:+.1f} %); "
        f"inactive/bit-identical ({len(inactive)}: {', '.join(inactive)}) "
        f"{inact_s['median_pct']:+.1f} % (98 % CI {inact_s['ci_low_pct']:+.1f} to {inact_s['ci_high_pct']:+.1f} %)"
    )
    return info, note


def main() -> int:  # noqa: C901
    ap = argparse.ArgumentParser(
        description=__doc__.split("\n\n")[0],
        epilog=__doc__.split("\n\n", 1)[1],
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    ap.add_argument("--out", required=True, type=Path)
    ap.add_argument("--fix", required=True, type=Path)
    ap.add_argument("--env", required=True, action="append", metavar="LABEL=CMD")
    ap.add_argument("--limit", type=float, default=setting("pjl/config.json", "runtime_limit_pct", 5))
    ap.add_argument("--seeds", type=int, default=setting("pjl/config.json", "cost_seeds", 10))
    ap.add_argument("--warmup", type=int)
    ap.add_argument("--max-runs", type=int, default=400)
    ap.add_argument("--fresh", action="store_true", help="ignore prior cached pairs and time every pair anew")
    a = ap.parse_args()
    envs = dict(e.split("=", 1) for e in a.env if "=" in e)
    if len(envs) != len(a.env) or not a.fix.is_file():
        print("cost.py: each --env needs its own LABEL=CMD, and --fix must be a file", file=sys.stderr)
        return 2
    min_runs = max(2, 2 * len(envs))
    if not isinstance(a.seeds, int) or isinstance(a.seeds, bool) or a.seeds < 1 or not _pos_num(a.limit) or a.max_runs < min_runs:
        print(f"cost.py: need --seeds >= 1, --limit > 0, and --max-runs >= {min_runs}", file=sys.stderr)
        return 2
    if a.warmup is None:
        v = "sim/version.json"
        a.warmup = int(setting(v, "device", "cpu") != "cpu" or setting(v, "engine_in_export", False) is True)
    log = a.out / "pairs.jsonl"
    if a.fresh:
        for stale in (log, a.out / "cost.json", a.out / "cost.md"):
            stale.unlink(missing_ok=True)
    if held_back():
        print(f"cost.py: undecided, nothing timed: {HELD_BACK}", file=sys.stderr)
        return 3
    rows: list[dict[str, Any]] = []

    def run(env: str, i: int, side: str) -> dict[str, Any]:
        out = a.out / "runs" / env / f"{side}{i}"
        fill = {
            "{fix}": f"--diff {shlex.quote(str(a.fix))}" if side == "with" else "",
            "{side}": side,
            "{seed}": str(max(i, 0) % a.seeds),
            "{out}": shlex.quote(str(out)),
        }
        cmd = envs[env]
        for k, x in fill.items():
            cmd = cmd.replace(k, x)
        return one(shlex.split(cmd), out)

    key, companions = cache_key(envs, a.seeds, a.fix)
    kept: dict[tuple[str, int], dict[str, Any]] = {}
    if not a.fresh:
        for ln in log.read_text().splitlines() if log.is_file() else []:
            try:
                d = json.loads(ln)
            except ValueError:  # half a line, left by a killed run
                continue
            if isinstance(d, dict) and d.get("key") == key and "env" in d and "pair" in d and _valid_pair(d.get("got")):
                kept[d["env"], d["pair"]] = d["got"]
    throttled: list[dict[str, Any]] = []

    def pair(env: str, i: int) -> float:
        cached = kept.get((env, i))
        if cached is not None:
            got = cached
        else:
            if held_back():
                print(f"cost.py: warning: {env} pair {i} skipped before timing: {HELD_BACK}", file=sys.stderr)
                throttled.append({"env": env, "pair": i, "when": "before"})
                raise _HeldBackError
            got = {s: run(env, i, s) for s in (("without", "with") if i % 2 == 0 else ("with", "without"))}
            if held_back():
                print(f"cost.py: warning: {env} pair {i} ran while held back: {HELD_BACK}", file=sys.stderr)
                throttled.append({"env": env, "pair": i, "when": "after"})
                rows.extend({"env": env, "pair": i, "side": s, **r, "held_back": True} for s, r in got.items())
                raise _HeldBackError
        for s in ("without", "with"):
            w = got[s].get("wall_s")
            if not _pos_num(w):
                raise RuntimeError(f"{env} pair {i} ({s}): wall_s must be a positive number (got {w!r})")
        steps = [got[s].get("steps") for s in ("without", "with")]
        if None not in steps and steps[0] != steps[1]:
            raise RuntimeError(
                f"{env} pair {i}: {steps[0]} steps without the fix, {steps[1]} with it: the times do not compare the same "
                "work. Time a fixed number of steps"
            )
        if cached is None:
            a.out.mkdir(parents=True, exist_ok=True)
            with log.open("a") as f:
                f.write("\n" + json.dumps({"key": key, "env": env, "pair": i, "got": got}))
        rows.extend({"env": env, "pair": i, "side": s, **r} for s, r in got.items())
        return math.log(got["with"]["wall_s"] / got["without"]["wall_s"])

    def same(env: str) -> bool:
        hashes: dict[int, list[str | None]] = {}
        for r in rows:
            if r["env"] == env and not r.get("held_back"):
                hashes.setdefault(r["pair"], []).append(r.get("state_hash"))
        return bool(hashes) and all(len(v) == 2 and v[0] is not None and v[0] == v[1] for v in hashes.values())

    try:
        for env in envs:
            for w in range(a.warmup if (env, 0) not in kept else 0):
                if held_back():
                    print(f"cost.py: warning: warmup {env} interrupted: {HELD_BACK}", file=sys.stderr)
                    throttled.append({"env": env, "pair": -1 - w, "when": "warmup"})
                    raise _HeldBackError
                run(env, -1 - w, "without"), run(env, -1 - w, "with")
                if held_back():
                    print(f"cost.py: warning: warmup {env} ran while held back: {HELD_BACK}", file=sys.stderr)
                    throttled.append({"env": env, "pair": -1 - w, "when": "warmup"})
                    raise _HeldBackError
        verdict, x, still = decide(list(envs), pair, a.limit, a.max_runs, same)
    except _HeldBackError:
        verdict = "undecided"
        x = _ratios_from_rows(list(envs), rows)
        still = []
    except RuntimeError as e:
        print(f"cost.py: {e}", file=sys.stderr)
        return 2

    def med(env: str, side: str, k: str) -> float:
        v = [r[k] for r in rows if r["env"] == env and r["side"] == side and not r.get("held_back") and r.get(k) is not None]
        return st.median(v) if v else float("nan")

    identical = [e for e in envs if same(e)]
    unsettled = [e for e in still if verdict == "pass" and e in identical]  # noise: the fix is not what makes it look slow
    still = [e for e in still if e not in unsettled]
    allx = pooled(x)
    clean_runs = [r for r in rows if not r.get("held_back")]
    if allx:
        lo, hi = interval(allx) if len(allx) > 1 else (float("nan"),) * 2
        summary = (
            f"run time {_pct(st.median(allx)):+.1f} % (98 % interval {_pct(lo):+.1f} to {_pct(hi):+.1f} %, limit {a.limit:g} %) "
            f"over {len(envs)} environments, {len(clean_runs)} runs"
        )
    else:
        summary = f"no complete clean rounds timed (limit {a.limit:g} %) over {len(envs)} environments, {len(clean_runs)} runs"
    line = (
        f"{verdict}: {summary}"
        + (f"; {'slow' if verdict == 'fail' else 'open'}: {', '.join(still)}" if still else "")
        + (f"; bit-identical results, noisy times: {', '.join(unsettled)}" if unsettled else "")
        + (f"; held back at background priority ({len(throttled)} affected pair(s))" if throttled else "")
    )
    open_over_limit = {e: round(_pct(st.median(x[e])), 2) for e in still if x.get(e) and _pct(st.median(x[e])) > a.limit}
    notes: list[str] = []
    if open_over_limit:
        parts = ", ".join(f"{e} ({m:+.1f} %)" for e, m in open_over_limit.items())
        notes.append(
            f"warning: open environment(s) with median above {a.limit:g} % limit: {parts} "
            f"(overall verdict is {verdict}, but overhead in those environments is not ruled within the limit)"
        )
    breakdown, breakdown_note = _breakdown(list(envs), x, identical)
    if breakdown_note:
        notes.append(breakdown_note)
    if throttled:
        notes.append(f"warning: {HELD_BACK} (affected pairs excluded from cache and verdict)")
    table = ["| environment | pairs | without s | with s | difference | without MB | with MB |", "|---|---|---|---|---|---|---|"]
    table += [
        f"| {e} | {len(v)} | {med(e, 'without', 'wall_s'):.2f} | {med(e, 'with', 'wall_s'):.2f} | "
        f"{(_pct(st.median(v)) if v else float('nan')):+.1f} % | "
        f"{med(e, 'without', 'peak_rss_mb'):.0f} | {med(e, 'with', 'peak_rss_mb'):.0f} |"
        for e, v in x.items()
    ]
    a.out.mkdir(parents=True, exist_ok=True)
    record: dict[str, Any] = {
        "verdict": verdict,
        "line": line,
        "limit_pct": a.limit,
        "open": still,
        "identical": identical,
        "fix": {"file": str(a.fix), "sha256": hashlib.sha256(a.fix.read_bytes()).hexdigest()},
        "warmup": a.warmup,
        "envs": envs,
        "runs": rows,
    }
    if companions:
        record["companions"] = companions
    if open_over_limit:
        record["open_over_limit"] = open_over_limit
    if breakdown:
        record["breakdown"] = breakdown
    if throttled:
        record["held_back_pairs"] = throttled
    (a.out / "cost.json").write_text(json.dumps(record, indent=1))
    md_lines = [line, "", *table] + (["", *notes] if notes else [])
    (a.out / "cost.md").write_text("\n".join(md_lines) + "\n")
    for note in notes:
        print(f"cost.py: {note}", file=sys.stderr)
    print(line)
    return {"pass": 0, "fail": 1}.get(verdict, 3)


if __name__ == "__main__":
    sys.exit(main())
