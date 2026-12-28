#!/usr/bin/env python3
"""suite.py --repo CLONE --rev REV --py PY [--tests PATH ...] [--args "..."]: the upstream test suite on one version, run once.

Checks REV (a commit or branch) out into its own folder, runs `PY -m pytest` there under the memory cap, and keeps the result
in pjl/cache/suites/ under the content of REV, the command and the environment.  The same call again, by any role, returns the
kept result at once, so the suite before a fix runs once per version.  While pytest runs it holds one of the machine-wide
slots ($PJL_SLOTS, README rule 6), so never start it from a command that holds one.

  --against REV0        also run (or reuse) REV0 and list every test whose outcome differs: this is the before/after check
  --sample N [--new T]  rerun N kept tests drawn at random (and every test id T given) and compare them with the kept
                        result: how the Reviewer checks a result without repeating it all
  --tests PATH          what pytest is given (default: the suite's own default); --args="...": pytest arguments, with the
                        equals sign (default: -q --continue-on-collection-errors, so a test file that cannot be imported
                        counts as one error and the rest still run)
  --idle-min M          kill the suite when no test starts or ends for M minutes (default 15); the test it hung in is
                        reported as `hung`, like one that ends the interpreter.  A test in which something else killed pytest (the
                        kernel, when memory runs out) is reported as `killed`.  A suite that has finished but does not exit is killed after 20 s.
  --jobs N              split the test files over N processes (default 1; only for suites whose files are independent)

  --fresh               run again even when there is a kept result

Prints one JSON line: counts, `hung`, `killed`, `kept` (reused), the result file; with --against also `changed`, and `error_on_both`: test
files that fail to import on both sides, which say nothing about the fix.  Exit 0 when nothing differs (no --against: when the
suite ran), 1 when a test changed or a sample disagrees, 2 on bad arguments, 3 when a suite or a sample did not reach its end (`complete`
false: the comparison misses tests; such a result is not reused), 4 when no test could run (pytest itself failed).  A suite that is not pytest: run it yourself under pjl/capped.sh.
"""
import argparse
import hashlib
import json
import os
import random
import shlex
import shutil
import signal
import subprocess
import sys
import tempfile
import time
from collections import Counter
from pathlib import Path

PJL = Path(__file__).resolve().parent
sys.path.insert(0, str(PJL / "lib"))
from common import acquire_slot   # noqa: E402

CACHE = PJL / "cache"
MEMORY = "pytest was killed from outside, mostly because memory ran out (raise CAP, or see dmesg)"


def stop(code, text):
    print(f"suite.py: {text}", file=sys.stderr)
    raise SystemExit(code)


def git(repo, *args):
    r = subprocess.run(["git", "-C", str(repo), *args], text=True, capture_output=True)
    if r.returncode:
        stop(2, f"git {' '.join(args)}: {r.stderr.strip()}")
    return r.stdout.strip()


def checkout(repo, rev):
    """-> (tree id, folder with REV checked out; made once per content)."""
    sha, tree = git(repo, "rev-parse", rev + "^{commit}"), git(repo, "rev-parse", rev + "^{tree}")
    d = CACHE / "trees" / tree[:16]
    if not (d / ".git").is_dir():
        d.parent.mkdir(parents=True, exist_ok=True)
        tmp = Path(tempfile.mkdtemp(prefix="new-", dir=d.parent))
        try:
            subprocess.run(["git", "clone", "-q", "--no-checkout", str(Path(repo).resolve()), str(tmp)], check=True)
            git(tmp, "checkout", "-q", "--detach", sha)
            try:
                tmp.rename(d)
            except OSError:   # another call made it meanwhile
                shutil.rmtree(tmp, ignore_errors=True)
        except BaseException:
            shutil.rmtree(tmp, ignore_errors=True)
            raise
    return tree, d


def read_events(f):
    """-> ({test: outcome}, the test running at the end or None, pytest's exit status or None when it did not finish)."""
    out, running, done = {}, None, None
    for line in f.read_text(encoding="utf-8").splitlines() if f.is_file() else []:
        try:
            e = json.loads(line)
        except ValueError:
            continue
        if "start" in e:
            running = e["start"]
            out.setdefault(running, "passed?")
        elif "test" in e:
            if out.get(e["test"]) not in ("failed", "error"):
                out[e["test"]] = e["outcome"]
        elif "finished" in e:
            running, done = None, e["finished"]
    return {t: "passed" if o == "passed?" and t != running else o for t, o in out.items() if o != "passed?" or t != running}, running, done


def tool_hash(root=None):
    """Hash of suite.py and lib/suite_plugin.py, so a change to the tool code changes the suite cache key."""
    root = PJL if root is None else Path(root)
    h = hashlib.sha256()
    for rel in ("suite.py", "lib/suite_plugin.py"):
        h.update(rel.encode() + b"\0")
        h.update((root / rel).read_bytes())
        h.update(b"\0")
    return h.hexdigest()


def cache_key(tree, py, tests, args, envid, root=None):
    """Cache id for one suite run: tree, command, environment and the tool code that runs it."""
    return hashlib.sha256(json.dumps([tree, py, tests, args, envid, tool_hash(root)]).encode()).hexdigest()[:16]


def run_pytest(tree_dir, py, args, targets, log, idle_s):
    """-> (*read_events of the run, "hung" | "killed" | None): how it stopped when it did not reach its end.  `killed`: by a
    signal that suite.py did not send, mostly the kernel's when memory runs out."""
    events = log.with_suffix(".events")
    events.unlink(missing_ok=True)
    env = {**os.environ, "PJL_SUITE_EVENTS": str(events),
           "PYTHONPATH": os.pathsep.join([str(tree_dir), *([str(tree_dir / "src")] if (tree_dir / "src").is_dir() else []), str(PJL / "lib"), *filter(None, [os.environ.get("PYTHONPATH")])]),
           # not on the command line: some test files read sys.argv when they are imported
           "PYTEST_ADDOPTS": " ".join([os.environ.get("PYTEST_ADDOPTS", ""), shlex.join(["-p", "suite_plugin", *args, *targets])])}
    cmd = [str(PJL / "capped.sh"), py, "-m", "pytest"]
    with open(log, "w") as f:
        p = subprocess.Popen(cmd, cwd=tree_dir, env=env, stdout=f, stderr=subprocess.STDOUT, start_new_session=True)
        size, last, ended, ours = -1, time.monotonic(), None, False
        while p.poll() is None:
            time.sleep(0.5)
            if p.poll() is not None:
                break
            now, n = time.monotonic(), events.stat().st_size if events.is_file() else 0
            if n != size:
                size, last = n, now
                ended = now if read_events(events)[2] is not None else None
            if (ended and now - ended > 20) or now - last > idle_s:
                ours = True
                for sig, wait in ((signal.SIGTERM, 3), (signal.SIGKILL, None)):
                    try:
                        os.killpg(p.pid, sig)
                    except (ProcessLookupError, PermissionError):   # EPERM possible on a zombie-only group
                        pass
                    try:
                        p.wait(timeout=wait)
                    except subprocess.TimeoutExpired:
                        pass
                break
    got = read_events(events)
    how = None if got[2] is not None else "killed" if not ours and p.returncode in (-signal.SIGKILL, 128 + signal.SIGKILL) else "hung"
    return *got, how


def suite(a, rev):
    """Run or reuse the suite on rev -> (record, folder of the checkout)."""
    tree, d = checkout(a.repo, rev)
    try:
        r = subprocess.run([a.py, "-c", "import sys, importlib.metadata as m; print(sys.version, sorted((x.metadata['Name'] or '', "
                            "x.version) for x in m.distributions()))"], text=True, capture_output=True)
    except OSError as e:
        stop(2, f"--py {a.py}: cannot start ({e})")
    if r.returncode:
        stop(2, f"--py {a.py}: exit {r.returncode}: {(r.stderr or r.stdout).strip()[-300:]}")
    envid = r.stdout
    key = cache_key(tree, a.py, a.tests, a.args, envid)
    f = CACHE / "suites" / f"{key}.json"
    if f.is_file() and not a.fresh:
        old = json.loads(f.read_text())
        if old["complete"]:
            return {**old, "kept": True}, d
    f.parent.mkdir(parents=True, exist_ok=True)
    t0, args = time.monotonic(), shlex.split(a.args)
    groups = [a.tests]
    if a.jobs > 1:
        files = sorted(str(x.relative_to(d)) for t in (a.tests or ["."])
                       for x in ([d / t] if (d / t).is_file() else list((d / t).rglob("test_*.py")) + list((d / t).rglob("*_test.py"))))
        groups = [g for g in (files[i::a.jobs] for i in range(a.jobs)) if g] or [a.tests]
    from concurrent.futures import ThreadPoolExecutor
    with acquire_slot("suite.py"), ThreadPoolExecutor(len(groups)) as ex:
        parts = list(ex.map(lambda ig: run_pytest(d, a.py, args, ig[1], f.with_name(f"{key}.{ig[0]}.log"), a.idle_min * 60),
                            enumerate(groups)))
    tests = {t: o for p in parts for t, o in p[0].items()}
    stopped = {p[1]: p[3] for p in parts if p[1]}
    tests.update(stopped)
    hung, killed = ([t for t, how in stopped.items() if how == x] for x in ("hung", "killed"))
    rec = {"rev": rev, "tree": tree, "py": a.py, "tests_arg": a.tests, "args": a.args, "counts": dict(Counter(tests.values())),
           "hung": hung, "killed": killed, "complete": all(p[2] in (0, 1, 5) for p in parts), "seconds": round(time.monotonic() - t0), "file": str(f),
           "logs": [str(f.with_name(f"{key}.{i}.log")) for i in range(len(groups))], "tests": tests}
    broken = [log for log, p in zip(rec["logs"], parts) if p[2] not in (0, 1, 5) and not p[1]]
    if broken or not tests:   # never kept, never reported as a result: tests would be missing from it
        why = MEMORY if any(p[3] == "killed" for p in parts) else "pytest itself failed, not a test"
        stop(4, f"{rev}: {why}; see {', '.join(broken or rec['logs'])}")
    f.write_text(json.dumps(rec, indent=1))
    return {**rec, "kept": False}, d


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0], epilog=__doc__.split("\n\n", 1)[1],
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--repo", required=True)
    ap.add_argument("--rev", required=True)
    ap.add_argument("--py", required=True)
    ap.add_argument("--tests", nargs="*", default=[])
    ap.add_argument("--args", default="-q --continue-on-collection-errors")
    ap.add_argument("--against")
    ap.add_argument("--sample", type=int, default=0)
    ap.add_argument("--new", nargs="*", default=[])
    ap.add_argument("--idle-min", type=float, default=15)
    ap.add_argument("--jobs", type=int, default=1)
    ap.add_argument("--fresh", action="store_true")
    a = ap.parse_args()
    a.py = str(Path(a.py).absolute()) if "/" in a.py else a.py
    before = suite(a, a.against)[0] if a.against else None
    rec, d = suite(a, a.rev)
    new = []
    for t in a.new:   # a file or a parametrized test stands for the ids under it
        ids = [x for x in rec["tests"] if x == t or x.startswith((t + "::", t + "["))]
        if not ids:
            stop(2, f"--new {t}: no such test in the result on {a.rev} ({rec['file']})")
        new += [x for x in ids if x not in new and "::" in x]
    if all(set(x["tests"].values()) == {"error"} for x in (before, rec) if x):
        stop(4, f"no test could be imported; see {rec['logs'][0]}")
    out = {k: rec[k] for k in ("rev", "counts", "hung", "killed", "complete", "kept", "seconds", "file")}
    bad, cut_sample = False, None
    if before:
        ids = sorted(set(before["tests"]) | set(rec["tests"]))
        out["against"] = {k: before[k] for k in ("rev", "counts", "hung", "killed", "complete", "kept", "seconds")}
        out["error_on_both"] = [t for t in ids if before["tests"].get(t) == rec["tests"].get(t) == "error"]
        out["changed"] = [f"{t}: {before['tests'].get(t, 'absent')} -> {rec['tests'].get(t, 'absent')}" for t in ids
                          if before["tests"].get(t) != rec["tests"].get(t)]
        bad = any(not c.endswith("absent -> passed") for c in out["changed"])
    if a.sample or new:
        pool = sorted(t for t, o in rec["tests"].items() if o not in ("hung", "killed") and t not in new and "::" in t)
        pick = random.Random().sample(pool, min(a.sample, len(pool))) + new
        log = CACHE / "suites" / f"sample-{os.getpid()}.log"
        with acquire_slot("suite.py"):
            got, running, _, how = run_pytest(d, a.py, shlex.split(a.args), pick, log, a.idle_min * 60)
        if how:   # it stopped early: the tests it did not reach say nothing
            cut_sample = f"the sample was {how} in {running or 'its start'}: {sum(t not in got for t in pick)} of {len(pick)} tests did not run"
            pick = [t for t in pick if t in got]
        out["sample"] = {"tests": len(pick), "log": str(log), "stopped": how, "disagree": [
            f"{t}: kept {rec['tests'].get(t, 'absent')}, now {got.get(t, 'absent')}" for t in pick if rec["tests"].get(t) != got.get(t)]}
        bad = bad or bool(out["sample"]["disagree"])
    print(json.dumps(out, ensure_ascii=False))
    cut = [x["rev"] for x in (before, rec) if x and not x["complete"]]
    if cut:
        print(f"suite.py: the suite did not reach its end on {', '.join(cut)}: tests after the one in `hung` or `killed` are missing. "
              "Leave that one out (--args=\"-q --continue-on-collection-errors --deselect ID\") and run again" +
              (f". `killed`: {MEMORY}" if any(x and x["killed"] for x in (before, rec)) else ""), file=sys.stderr)
    if cut_sample:
        print(f"suite.py: {cut_sample}" + (f": {MEMORY}" if out["sample"]["stopped"] == "killed" else ""), file=sys.stderr)
    return 1 if bad else 3 if cut or cut_sample else 0


if __name__ == "__main__":
    sys.exit(main())
