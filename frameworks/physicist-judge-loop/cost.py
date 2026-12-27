#!/usr/bin/env python3
"""cost.py --out DIR --fix F.diff --env LABEL=CMD [--env LABEL=CMD ...]: does the fix keep the run time within the limit?

Times every environment without and with the fix in alternating pairs, and stops as soon as the answer is clear.

  CMD   a command with these placeholders: {fix} (empty without the fix, `--diff F.diff` with it), {side} (`without` or
        `with`, for a script of your own that picks the export), {seed}, {out} (a folder for this run).  Its last JSON
        line on stdout, or {out}/run.json, gives wall_s and peak_rss_mb; without them the whole command is timed.
        It runs without a shell: write `env CAP=6G pjl/capped.sh ...` for a variable.
  --limit PCT      default: runtime_limit_pct of pjl/config.json (5)
  --seeds N        the first N seeds in turn (default: cost_seeds of pjl/config.json)
  --warmup N       untimed pairs per environment first, so that compiling kernels is not timed (default 1 when `device` of
                   sim/version.json is not cpu or `engine_in_export` is true, else 0)
  --max-runs N     stop here at the latest (default 400)

The rule.  One pair per environment per round.  From round 3 and 10 pairs on, the 98 % interval of the median time ratio
over all environments together decides: below the limit `pass`, above it `fail`.  An environment whose own median looks
slow (above half the limit) then gets at least 10 and up to 40 pairs of its own: if its own interval lies above the
limit the result is `fail`, however fast the others are; if it stays open it is listed under `open`.
Run it alone: no other heavy job, or the times mean nothing.  On a noisy machine it can take 40 minutes: start it in the
background, without a time limit.  Stopped early, the same call goes on where it was, unless the fix, the scene, the simulator
version or a file named in CMD changed.  Writes DIR/cost.json (every value) and DIR/cost.md, and prints
one line.  Exit 0 pass, 1 fail, 3 undecided (more runs, or a quieter machine), 2 bad arguments or a run that failed.
"""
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
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent / "lib"))
from inputs import digest   # noqa: E402

MIN_PAIRS, MIN_ROUNDS, CONF, ENV_MAX = 10, 3, 0.98, 40


def interval(x, conf=CONF, n_boot=1500, seed=0):
    """Bootstrap interval of the median (seeded: the same data give the same answer)."""
    rng = random.Random(seed)
    b = sorted(st.median(rng.choices(x, k=len(x))) for _ in range(n_boot))
    a = (1 - conf) / 2
    return b[int(a * n_boot)], b[int((1 - a) * n_boot) - 1]


def side_of(x, limit):
    lo, hi = interval(x)
    return "pass" if hi < limit else "fail" if lo > limit else None


def pooled(x):
    """The rounds every environment has, so that one with extra pairs of its own does not count more than the others."""
    n = min(map(len, x.values()))
    return [r for v in x.values() for r in v[:n]]


def decide(envs, pair, limit_pct, max_runs=400):
    """Run pair(env, i) -> log(time with / time without) until the rule decides -> (verdict, {env: [ratios]}, open)."""
    limit, x, verdict, still = math.log(1 + limit_pct / 100), {e: [] for e in envs}, None, []

    def runs():
        return 2 * sum(map(len, x.values()))
    def slow():
        return [e for e in envs if len(x[e]) >= MIN_PAIRS and side_of(x[e], limit) == "fail"]
    while verdict is None and runs() + 2 * len(envs) <= max_runs:
        for e in envs:
            x[e].append(pair(e, len(x[e])))
        if len(x[envs[0]]) >= MIN_ROUNDS and runs() >= 2 * MIN_PAIRS:
            verdict = side_of(pooled(x), limit)
            if slow():
                return "fail", x, slow()
    if verdict == "pass":
        for e in [e for e in envs if st.median(x[e]) > limit / 2]:   # looks slow: it needs its own answer
            while True:
                res = side_of(x[e], limit) if len(x[e]) >= MIN_PAIRS else None
                if res or len(x[e]) >= ENV_MAX or runs() + 2 > max_runs:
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


def measure_child(cmd):
    """Run cmd -> (returncode, peak_rss_mb, wall_s, stdout, stderr), with this run's own peak RSS.

    A small wrapper process forks and execs cmd, then uses os.wait4 to get the rusage of that one child (ru_maxrss is
    the largest resident set of all waited children, so asking for it in cost.py itself would mix runs together).  The
    wrapper writes its result to a temporary file, so cmd's stdout and stderr pass through unchanged.  It also takes the
    time, from the fork to the end of cmd, so that starting the wrapper's own Python is not counted.
    """
    with tempfile.TemporaryDirectory(prefix="pjl-cost-") as td:
        result = Path(td) / "rusage.json"
        try:
            r = subprocess.run([sys.executable, "-c", _RSS_WRAPPER, str(result), *cmd], text=True, capture_output=True)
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


def one(cmd, out):
    """-> {wall_s, peak_rss_mb} of one run."""
    out.mkdir(parents=True, exist_ok=True)
    (out / "run.json").unlink(missing_ok=True)
    rc, peak_rss_mb, wall_s, stdout, stderr = measure_child(cmd)
    rec = {"wall_s": wall_s, "peak_rss_mb": peak_rss_mb,
           "measured_by": "cost.py (whole command; memory is this run's peak)"}
    if rc:
        raise RuntimeError(f"exit {rc}: {' '.join(cmd)}\n{(stderr or stdout).strip()[-500:]}")
    texts = [ln for ln in reversed(stdout.splitlines()) if ln.lstrip().startswith("{")]
    if (out / "run.json").is_file():
        texts.append((out / "run.json").read_text())
    for t in texts:
        try:
            d = json.loads(t)
        except ValueError:
            continue
        if "wall_s" in d:
            return {k: d.get(k) for k in ("wall_s", "peak_rss_mb", "state_hash")}
    return rec


def setting(path, key, default):
    try:
        return json.loads(Path(path).read_text()).get(key, default)
    except (OSError, ValueError):
        return default


def _pos_num(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v) and v > 0


def _valid_pair(got):
    return (isinstance(got, dict)
            and all(isinstance(got.get(s), dict) and _pos_num(got[s].get("wall_s")) for s in ("without", "with")))


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0], epilog=__doc__.split("\n\n", 1)[1],
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", required=True, type=Path)
    ap.add_argument("--fix", required=True, type=Path)
    ap.add_argument("--env", required=True, action="append", metavar="LABEL=CMD")
    ap.add_argument("--limit", type=float, default=setting("pjl/config.json", "runtime_limit_pct", 5))
    ap.add_argument("--seeds", type=int, default=setting("pjl/config.json", "cost_seeds", 10))
    ap.add_argument("--warmup", type=int)
    ap.add_argument("--max-runs", type=int, default=400)
    a = ap.parse_args()
    envs = dict(e.split("=", 1) for e in a.env if "=" in e)
    if len(envs) != len(a.env) or not a.fix.is_file():
        print("cost.py: each --env needs its own LABEL=CMD, and --fix must be a file", file=sys.stderr)
        return 2
    min_runs = max(2, 2 * len(envs))
    if (not isinstance(a.seeds, int) or isinstance(a.seeds, bool) or a.seeds < 1
            or not _pos_num(a.limit) or a.max_runs < min_runs):
        print(f"cost.py: need --seeds >= 1, --limit > 0, and --max-runs >= {min_runs}", file=sys.stderr)
        return 2
    if a.warmup is None:
        v = "sim/version.json"
        a.warmup = int(setting(v, "device", "cpu") != "cpu" or setting(v, "engine_in_export", False) is True)
    rows = []

    def run(env, i, side):
        out = a.out / "runs" / env / f"{side}{i}"
        fill = {"{fix}": f"--diff {shlex.quote(str(a.fix))}" if side == "with" else "", "{side}": side,
                "{seed}": str(max(i, 0) % a.seeds), "{out}": shlex.quote(str(out))}
        cmd = envs[env]
        for k, x in fill.items():
            cmd = cmd.replace(k, x)
        return one(shlex.split(cmd), out)
    log, key = a.out / "pairs.jsonl", hashlib.sha256(json.dumps([envs, a.seeds, digest(Path.cwd(), envs.values())]).encode() + a.fix.read_bytes()).hexdigest()
    kept = {}
    for ln in log.read_text().splitlines() if log.is_file() else []:
        try:
            d = json.loads(ln)
        except ValueError:   # half a line, left by a killed run
            continue
        if isinstance(d, dict) and d.get("key") == key and "env" in d and "pair" in d and _valid_pair(d.get("got")):
            kept[d["env"], d["pair"]] = d["got"]

    def pair(env, i):
        got = kept.get((env, i)) or {s: run(env, i, s) for s in (("without", "with") if i % 2 == 0 else ("with", "without"))}
        for s in ("without", "with"):
            w = got[s].get("wall_s")
            if not _pos_num(w):
                raise RuntimeError(f"{env} pair {i} ({s}): wall_s must be a positive number (got {w!r})")
        if (env, i) not in kept:
            a.out.mkdir(parents=True, exist_ok=True)
            with log.open("a") as f:
                f.write("\n" + json.dumps({"key": key, "env": env, "pair": i, "got": got}))
        rows.extend({"env": env, "pair": i, "side": s, **r} for s, r in got.items())
        return math.log(got["with"]["wall_s"] / got["without"]["wall_s"])
    try:
        for env in envs:
            for w in range(a.warmup if (env, 0) not in kept else 0):
                run(env, -1 - w, "without"), run(env, -1 - w, "with")
        verdict, x, still = decide(list(envs), pair, a.limit, a.max_runs)
    except RuntimeError as e:
        print(f"cost.py: {e}", file=sys.stderr)
        return 2

    def pct(v):
        return 100 * (math.exp(v) - 1)

    def med(env, side, key):
        v = [r[key] for r in rows if r["env"] == env and r["side"] == side and r.get(key) is not None]
        return st.median(v) if v else float("nan")
    allx = pooled(x)
    lo, hi = interval(allx) if len(allx) > 1 else (float("nan"),) * 2
    line = (f"{verdict}: run time {pct(st.median(allx)):+.1f} % (98 % interval {pct(lo):+.1f} to {pct(hi):+.1f} %, limit "
            f"{a.limit:g} %) over {len(envs)} environments, {len(rows)} runs" +
            (f"; {'slow' if verdict == 'fail' else 'open'}: {', '.join(still)}" if still else ""))
    table = ["| environment | pairs | without s | with s | difference | without MB | with MB |", "|---|---|---|---|---|---|---|"]
    table += [f"| {e} | {len(v)} | {med(e, 'without', 'wall_s'):.2f} | {med(e, 'with', 'wall_s'):.2f} | {pct(st.median(v)):+.1f} % | "
              f"{med(e, 'without', 'peak_rss_mb'):.0f} | {med(e, 'with', 'peak_rss_mb'):.0f} |" for e, v in x.items()]
    a.out.mkdir(parents=True, exist_ok=True)
    (a.out / "cost.json").write_text(json.dumps({"verdict": verdict, "line": line, "limit_pct": a.limit, "open": still,
                                                 "fix": {"file": str(a.fix), "sha256": hashlib.sha256(a.fix.read_bytes()).hexdigest()},
                                                 "warmup": a.warmup, "envs": envs, "runs": rows}, indent=1))
    (a.out / "cost.md").write_text("\n".join([line, "", *table]) + "\n")
    print(line)
    return {"pass": 0, "fail": 1}.get(verdict, 3)


if __name__ == "__main__":
    sys.exit(main())
