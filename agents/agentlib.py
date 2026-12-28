#!/usr/bin/env python3
"""Shared library of coding-agent command templates, for frameworks to reuse (stdlib only).

This module does not choose an agent and does not ask anyone: each framework asks its user which agent and model to
use for each of its agent slots (its "agent signature", in frameworks/<id>/framework.json), saves the answers in its
own workspace config, and passes the chosen agent here to be started.  What is shared:

  known_agents()              the templates in agents/agents.json (Claude Code, Codex, ...), each marked tested or not
  installed(agent)            is the agent's program on PATH?
  custom(id, template)        an agent from a user's own template line
  build_argv(agent, model, prompt, workspace, final)
  run(agent, model, prompt, workspace, logs, phase, record)
                              start one agent non-interactively (cwd = workspace, stdin closed), one at a time per log
                              directory (flock on <logs>/.lock); writes <logs>/<phase>-NN.{jsonl,err,txt} and appends one
                              line to <logs>/launches.jsonl: phase, nn, the framework's own fields (record), agent,
                              program, model, tested, start, end, seconds, exit, cmd (without the prompt), cost_usd and
                              tokens when the agent reports them.

Templates: one line, split like a shell would (no shell is used); placeholders replaced inside each argument:
{prompt} (the whole prompt, one argument), {model}, {workspace} (absolute path), {final} (a file the agent writes its
final message to; optional).  To add an agent CLI: one entry in agents/agents.json (id, name, program, template,
output, tested: false until a framework has run its roles with it), or a custom template in a framework's config.

    python3 agents/agentlib.py list      known agents, installed or not, tested or not
"""

from __future__ import annotations

import contextlib
import datetime
import fcntl
import json
import os
import shlex
import shutil
import signal
import subprocess
import sys
import threading
import time
from collections.abc import Iterable, Iterator
from pathlib import Path
from types import FrameType
from typing import Any

HERE = Path(__file__).resolve().parent
KNOWN = HERE / "agents.json"


def known_agents() -> list[dict[str, Any]]:
    agents: list[dict[str, Any]] = json.loads(KNOWN.read_text(encoding="utf-8"))["agents"]
    return agents


def get(agent_id: str) -> dict[str, Any] | None:
    return next((dict(a) for a in known_agents() if a["id"] == agent_id), None)


def custom(agent_id: str, template: str, output: str = "text") -> dict[str, Any]:
    if "{prompt}" not in template:
        raise ValueError("a template must contain {prompt}")
    return {
        "id": agent_id,
        "name": agent_id,
        "program": shlex.split(template)[0],
        "template": template,
        "output": output,
        "tested": False,
        "model_hint": "",
    }


def installed(a: dict[str, Any]) -> bool:
    prog = a.get("program") or (shlex.split(a["template"])[0] if a.get("template") else "")
    return bool(prog) and shutil.which(prog) is not None


def needs_model(a: dict[str, Any]) -> bool:
    return "{model}" in a.get("template", "")


def next_run_number(logs: Path, phase: str) -> int:
    """Next <phase>-NN number: one more than the highest NN over this log folder's .jsonl transcripts and .md reports."""
    nums = []
    for ext in ("jsonl", "md"):
        for p in Path(logs).glob(f"{phase}-[0-9][0-9]*.{ext}"):
            stem = p.stem
            tail = stem[len(phase) + 1 :] if stem.startswith(phase + "-") else ""
            if tail.isdigit():
                nums.append(int(tail))
    return 1 + max(nums or [0])


def build_argv(a: dict[str, Any], model: str | None, prompt: str, ws: Path, final: Path) -> tuple[list[str], list[str]]:
    """-> (argv, the argv for logs with <prompt> in place of the prompt)."""
    subs = {"{prompt}": prompt, "{model}": model or "", "{workspace}": str(ws), "{final}": str(final)}

    def fill(tok: str, hide: bool = False) -> str:
        for k, v in subs.items():
            tok = tok.replace(k, "<prompt>" if (hide and k == "{prompt}") else v)
        return tok

    toks = shlex.split(a["template"])
    return [fill(t) for t in toks], [fill(t, hide=True) for t in toks]


def final_message(raw: str, output: str, final_file: Path | None) -> tuple[str | None, dict[str, Any]]:
    """-> (final text or None, info) for the agent's output kind."""
    return final_message_lines(raw.splitlines(), output, final_file)


def tail_text(path: Path, limit: int = 4000) -> str:
    """The last `limit` bytes of a file, decoded, without reading the whole file."""
    try:
        with path.open("rb") as f:
            f.seek(0, 2)
            size = f.tell()
            f.seek(max(0, size - limit))
            return f.read(limit).decode("utf-8", errors="replace")
    except OSError:
        return ""


def final_message_lines(  # noqa: C901
    lines: Iterable[str], output: str, final_file: Path | None
) -> tuple[str | None, dict[str, Any]]:
    """-> (final text or None, info) for the agent's output kind, reading an iterable of lines (streaming)."""
    info: dict[str, Any] = {}
    if output == "claude-stream-json":
        found, text = False, ""
        for line in lines:
            try:
                o = json.loads(line)
            except ValueError:
                continue
            if isinstance(o, dict) and o.get("type") == "result":
                found = True
                u = o.get("usage") or {}
                info = {
                    "cost_usd": o.get("total_cost_usd"),
                    "turns": o.get("num_turns"),
                    "is_error": o.get("is_error"),
                    "tokens": {
                        k: u.get(k)
                        for k in ("input_tokens", "output_tokens", "cache_read_input_tokens", "cache_creation_input_tokens")
                        if k in u
                    },
                }
                text = str(o.get("result") or "")
        if found:
            return text, info
    if output == "gemini-stream-json":
        chunks: list[str] = []
        last_text: str | None = None
        last_err: str | None = None

        def flush() -> None:
            nonlocal last_text
            if chunks:
                joined = "".join(chunks)
                if joined.strip():
                    last_text = joined
                chunks.clear()

        for line in lines:
            try:
                o = json.loads(line)
            except ValueError:
                continue
            if not isinstance(o, dict):
                continue
            t = o.get("type")
            if t == "message" and o.get("role") == "assistant":
                c = o.get("content")
                if isinstance(c, str) and c:
                    if not o.get("delta"):
                        flush()
                    chunks.append(c)
            elif t in ("tool_use", "tool_result") or (t == "message" and o.get("role") == "user"):
                flush()
            elif t == "error" and o.get("severity") == "error":
                m = o.get("message")
                if isinstance(m, str) and m:
                    last_err = m
            elif t == "result":
                stats, error = o.get("stats"), o.get("error")
                s = stats if isinstance(stats, dict) else {}
                is_err = o.get("status") != "success"
                info = {
                    "is_error": is_err,
                    "tokens": {k: s[k] for k in ("input_tokens", "output_tokens", "cached", "total_tokens") if k in s},
                }
                if "tool_calls" in s:
                    info["tool_calls"] = s["tool_calls"]
                if isinstance(s.get("models"), dict) and s["models"]:
                    info["models"] = list(s["models"])
                err = error if isinstance(error, dict) else {}
                err_msg = err.get("message") if isinstance(err.get("message"), str) and err.get("message") else None
                if err_msg or (is_err and last_err):
                    info["error"] = err_msg or last_err
        flush()
        if not info and last_err:
            info = {"is_error": True, "error": last_err}
        if last_text is not None or info:
            return last_text, info
    if final_file is not None and final_file.is_file():
        return final_file.read_text(encoding="utf-8", errors="replace"), {}
    return None, {}


def _stop_group(proc: subprocess.Popen[bytes], grace: float = 2.0) -> None:
    """Stop the process and every process in its process group: SIGTERM, then SIGKILL (also when interrupted meanwhile)."""

    def send(sig: int) -> None:
        with contextlib.suppress(ProcessLookupError, PermissionError):  # macOS: PermissionError when only zombies are left
            os.killpg(proc.pid, sig)

    try:
        with contextlib.suppress(subprocess.TimeoutExpired):
            send(signal.SIGTERM)
            proc.wait(timeout=grace)
    finally:
        send(signal.SIGKILL)
    with contextlib.suppress(subprocess.TimeoutExpired):
        proc.wait(timeout=grace)


@contextlib.contextmanager
def _signals_as_exit() -> Iterator[None]:
    """SIGTERM and SIGHUP end the launcher as an exception, like Ctrl-C, so that it stops its agent first."""

    def leave(signum: int, _frame: FrameType | None) -> None:
        raise SystemExit(128 + signum)

    old: dict[int, Any] = {}
    if threading.current_thread() is threading.main_thread():  # only there may handlers be set
        for s in (signal.SIGTERM, signal.SIGHUP):
            if signal.getsignal(s) is signal.SIG_DFL:  # not one that is ignored (nohup) or handled by the caller
                old[s] = signal.signal(s, leave)
    try:
        yield
    finally:
        for number, handler in old.items():
            signal.signal(number, handler)


def run(
    a: dict[str, Any],
    model: str | None,
    prompt: str,
    ws: Path,
    logs: Path,
    phase: str,
    record: dict[str, Any] | None = None,
    timeout: float | None = None,
) -> int:
    """Start one agent; returns its exit code (3: another launch holds the lock of this log directory, 124: stopped
    after timeout seconds).  The agent runs in a process group of its own, which is stopped as a whole at the timeout and
    when the launcher itself is interrupted (Ctrl-C, SIGTERM, SIGHUP)."""
    ws, logs = Path(ws).resolve(), Path(logs)
    logs.mkdir(parents=True, exist_ok=True)
    lock = (logs / ".lock").open("a")  # stays open: the lock is held until this launch ends
    try:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:
        print(f"agentlib: another launch is running (lock held on {logs / '.lock'}); one at a time", file=sys.stderr)
        return 3
    nn = next_run_number(logs, phase)
    base = logs / f"{phase}-{nn:02d}"
    final = Path(f"{base}.final")
    argv, shown = build_argv(a, model, prompt, ws, final)
    t0, start = time.monotonic(), datetime.datetime.now().astimezone().isoformat(timespec="seconds")
    timed_out = False
    try:
        with Path(f"{base}.jsonl").open("wb") as out, Path(f"{base}.err").open("wb") as err, _signals_as_exit():
            proc = subprocess.Popen(argv, cwd=ws, stdin=subprocess.DEVNULL, stdout=out, stderr=err, start_new_session=True)
            try:
                rc = proc.wait(timeout=timeout)
            except subprocess.TimeoutExpired:
                timed_out = True
                _stop_group(proc)
                rc = 124
            except BaseException:  # Ctrl-C reaches only the launcher: the agent is in another process group
                _stop_group(proc)
                raise
    except OSError as e:
        print(f"agentlib: cannot start {argv[0]}: {e}", file=sys.stderr)
        rc = 127
    jsonl = Path(f"{base}.jsonl")
    output = a.get("output", "text")
    if output in ("claude-stream-json", "gemini-stream-json") and jsonl.exists():
        with jsonl.open(encoding="utf-8", errors="replace") as lines:
            text, info = final_message_lines(lines, output, final)
    else:
        text, info = final_message("", output, final)
    if text is None:
        text = tail_text(jsonl) if jsonl.exists() else ""
    Path(f"{base}.txt").write_text(text.strip() + "\n", encoding="utf-8")
    final.unlink(missing_ok=True)
    rec = {
        "phase": phase,
        "nn": nn,
        **(record or {}),
        "agent": a["id"],
        "program": Path(argv[0]).name,
        "model": model or None,
        "tested": bool(a.get("tested")),
        "start": start,
        "end": datetime.datetime.now().astimezone().isoformat(timespec="seconds"),
        "seconds": round(time.monotonic() - t0, 1),
        "exit": rc,
        "cmd": shown,
        **info,
    }
    if timed_out and timeout:
        rec["timed_out"] = True
        print(f"agentlib: {phase} stopped: still running after {timeout / 60:g} minutes", file=sys.stderr)
    with (logs / "launches.jsonl").open("a", encoding="utf-8") as f:
        f.write(json.dumps(rec, ensure_ascii=False) + "\n")
    print(f"{base}.txt")
    return rc


if __name__ == "__main__":
    if sys.argv[1:] != ["list"]:
        sys.exit(__doc__)
    for d in known_agents():
        print(
            f"{d['id']:<12} {d['name']:<20} {'installed' if installed(d) else 'not found':<10} "
            f"{'tested' if d.get('tested') else 'UNTESTED'}  {d['template']}"
        )
