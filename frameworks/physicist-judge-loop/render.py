#!/usr/bin/env python
"""Render an HTML page (explanation.html, card.html, ...) to PNG screenshots with headless Chromium.

    python3 pjl/render.py PAGE.html --out DIR [--width 1100] [--phone] [--dark]
                                        [--at SECONDS ...] [--select [CSS]] [--contact-sheet]

Writes DIR/page_01.png, page_02.png, ... : the full page cut into tiles of at most 1600 px height, in order from the
top, so each can be opened with an image reader.  --phone renders at 400 px width; --dark emulates
prefers-color-scheme: dark (light otherwise); --width sets the width (default 1100, ignored with --phone).
--open-details opens every <details> expander before capturing (by default the page is captured as loaded, with them
closed, which is how a reader first sees it).  --contact-sheet also writes DIR/contact_sheet.png tiling all rendered
PNGs with filename labels.  Old generated tiles (page_*.png, el_*.png, contact_sheet.png) in DIR are removed first:
use a separate --out for each render whose images you want to keep.
--at 0 1.5 3 freezes every animation at exactly those times after load (SVG SMIL via setCurrentTime, CSS animations and
transitions via Animation.currentTime, also inside shadow roots) and writes page_t<sec>_NN.png per time; without --at
the page is captured once, as loaded, with animations running (timing then arbitrary).  <video> elements are not
played: an mp4 shows its poster or first frame.
--select [CSS] also writes one PNG per matching element (shadow roots included), named el_<order>_<tag>_<id>.png
(<id> is the element's id, else the id of the nearest ancestor with one, else its order).  Without a value the selector is
"figure, .eq, svg:not(figure svg)": every figure, every equation, every svg outside a figure.  With --at the file name
also carries t<sec>.
Host names do not resolve (--host-resolver-rules), so the page cannot load anything by name; an IP address is
not blocked, and the browser runs without its sandbox (--no-sandbox): render only pages you trust (your own run's).  Prints one JSON line: output directory, file names written,
width, page height, horizontal overflow (scrollWidth > width: a phone-width problem), console errors, failed requests.

Requirement: a Chromium-family headless browser, driven over the DevTools pipe (no browser-automation package needed).
Browser: $PJL_CHROME if set, else the newest one in this user's Playwright browser cache (or, on macOS, a standard
Chromium-family app in /Applications or ~/Applications; see find_chrome); without one the tool exits with an error.
Shared libraries or math fonts a Linux system lacks may be unpacked, without root, into pjl/.render-libs/root
(git-ignored; see README, "Requirements"); they are used only if present.  The tool caps itself
(re-executes under pjl/capped.sh, cap $PJL_CAP_RENDER, default 2G), refuses to start if MemAvailable <
$PJL_MIN_FREE_MB (default 4096), and runs one at a time (flock on pjl-render.lock in $PJL_LOCK_DIR, default the system temp directory).  Exit codes: 0 ok; 2 bad
arguments; 6 not enough memory available; 1 other error (including no browser).
"""  # noqa: E501  # --help prints it

import argparse
import base64
import contextlib
import fcntl
import html
import json
import math
import os
import re
import subprocess
import sys
import tempfile
import time
from collections.abc import Mapping, Sequence
from pathlib import Path
from types import ModuleType
from typing import Any

HERE = Path(__file__).resolve().parent
LOCK = Path(os.environ.get("PJL_LOCK_DIR") or tempfile.gettempdir()) / "pjl-render.lock"
TILE = 1600
SHEET_WIDTH = 1600
SHEET_MAX_HEIGHT = 16000
SHEET_MAX_COLS = 8
DEFAULT_SELECT = "figure, .eq, svg:not(figure svg)"
_IGNORED_BLOCKS = re.compile(r"<(style|script|pre)\b[^>]*>.*?</\1\s*>", re.I | re.S)
_CODE_BLOCKS = re.compile(r"<code\b[^>]*>.*?</code\s*>", re.I | re.S)
_TEMPLATE_COMMENT = re.compile(r"<!--\s*/?example\s*-->")
_PLACEHOLDER_PATTERNS = (
    re.compile(r"\bCASE-ID\b"),
    re.compile(r"\b(?:TODO|TBD|FIXME|PLACEHOLDER|REPLACE_ME)\b"),
    re.compile(r"\{\{[^{}\n]{1,60}\}\}"),
    re.compile(r"\[\[(?=[^\[\]\n]*[A-Za-z])[^\[\]\n]{1,60}\]\]"),
    re.compile(r"\[(?:TODO|TBD|FIXME|INSERT|FILL|REPLACE|PLACEHOLDER)\b[^\]\n]{0,60}\]", re.I),
    re.compile(r"<(?:CASE[-_ ]?ID|TODO|TBD|FIXME|PLACEHOLDER|INSERT|FILL|REPLACE|YOUR\b)[^>\n]{0,40}>", re.I),
)
MAC_APP_DIRS = (Path("/Applications"),)
MAC_APP_BUNDLES = (
    "Google Chrome.app/Contents/MacOS/Google Chrome",
    "Chromium.app/Contents/MacOS/Chromium",
    "Brave Browser.app/Contents/MacOS/Brave Browser",
    "Microsoft Edge.app/Contents/MacOS/Microsoft Edge",
)


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("page", help="HTML file")
    ap.add_argument("--out", required=True, help="output directory (created)")
    ap.add_argument("--width", type=int, default=1100, help="viewport width in px; default 1100")
    ap.add_argument("--phone", action="store_true", help="width 400 px")
    ap.add_argument("--dark", action="store_true", help="emulate prefers-color-scheme: dark")
    ap.add_argument("--at", type=float, nargs="+", metavar="S", help="freeze animations at these seconds after load")
    ap.add_argument(
        "--open-details", action="store_true", help="open every <details> expander (also inside shadow roots) before capturing"
    )
    ap.add_argument(
        "--select",
        nargs="?",
        const=DEFAULT_SELECT,
        metavar="CSS",
        help=f"also one PNG per matching element (default selector: {DEFAULT_SELECT!r})",
    )
    ap.add_argument(
        "--contact-sheet",
        action="store_true",
        help="also write contact_sheet.png tiling all rendered PNGs with filename labels",
    )
    a = ap.parse_args(argv)
    if not Path(a.page).is_file():
        ap.error(f"{a.page}: no such file")
    if a.phone:
        a.width = 400
    if not 200 <= a.width <= 4000:
        ap.error("--width must be 200..4000")
    return a


def _natural_key(s: str) -> list[int | str]:
    return [int(p) if p.isdigit() else p for p in re.split(r"(\d+)", s)]


def _is_exec(p: Path) -> bool:
    return p.is_file() and os.access(p, os.X_OK)


def _newest_glob(root: Path, patterns: Sequence[str]) -> str | None:
    hits = [str(p) for pat in patterns for p in root.glob(pat) if _is_exec(p)]
    return max(hits, key=_natural_key) if hits else None


def missing_libs() -> str:
    """-> the libraries the browser misses, when `ldd` names them (Linux), else how to look."""
    if not str(sys.platform).startswith("linux"):  # str(): mypy checks both systems
        return " (does `otool -L` of the binary report missing libraries?)"
    look = " (does `ldd` of the binary report missing libraries?)"
    env = {**os.environ, "LD_LIBRARY_PATH": f"{_render_libs()[0]}:{os.environ.get('LD_LIBRARY_PATH', '')}".rstrip(":")}
    try:
        out = subprocess.run(["ldd", find_chrome()], text=True, capture_output=True, env=env, check=False).stdout
    except (OSError, SystemExit):  # no ldd, or no browser
        return look
    names = [ln.split()[0] for ln in out.splitlines() if "not found" in ln]
    return (
        f": `ldd` misses {', '.join(names)}; unpack their packages into pjl/.render-libs/root (README, Tools)" if names else look
    )


def find_chrome() -> str:
    if os.environ.get("PJL_CHROME"):
        return os.environ["PJL_CHROME"]
    home = Path.home()
    if str(sys.platform) == "darwin":
        cache = home / "Library/Caches/ms-playwright"
        for group in (
            (
                "chromium-*/chrome-mac*/Chromium.app/Contents/MacOS/Chromium",
                "chromium-*/chrome-mac*/Google Chrome for Testing.app/Contents/MacOS/Google Chrome for Testing",
            ),
            (
                "chromium_headless_shell-*/chrome-headless-shell-mac*/chrome-headless-shell",
                "chromium_headless_shell-*/chrome-mac*/headless_shell",
            ),
        ):
            found = _newest_glob(cache, group)
            if found:
                return found
        for app_dir in (*MAC_APP_DIRS, home / "Applications"):
            for rel in MAC_APP_BUNDLES:
                p = app_dir / rel
                if _is_exec(p):
                    return str(p)
        raise SystemExit(
            "render.py: no Chromium browser found in ~/Library/Caches/ms-playwright, /Applications, "
            "or ~/Applications (set PJL_CHROME)"
        )
    cache = home / ".cache/ms-playwright"
    for patterns in (
        ("chromium-*/chrome-linux*/chrome",),
        (
            "chromium_headless_shell-*/chrome-headless-shell-linux*/chrome-headless-shell",
            "chromium_headless_shell-*/chrome-linux*/headless_shell",
        ),
    ):
        found = _newest_glob(cache, patterns)
        if found:
            return found
    raise SystemExit("render.py: no Chromium browser found under ~/.cache/ms-playwright (set PJL_CHROME)")


def _render_libs() -> tuple[Path | None, Path | None]:
    """Unpacked Debian-multiarch libraries and fonts under .render-libs/root (Linux only)."""
    if not str(sys.platform).startswith("linux"):
        return None, None
    usr = HERE / ".render-libs" / "root" / "usr"
    return usr / "lib" / f"{os.uname().machine}-linux-gnu", usr / "share" / "fonts"


def _chrome_env(profile: Path | str, base_env: Mapping[str, str] | None = None) -> dict[str, str]:
    """Build Chromium's environment, wiring unpacked .render-libs fonts/libraries only when present."""
    env = dict(os.environ if base_env is None else base_env)
    libs, fonts = _render_libs()
    if fonts and fonts.is_dir():
        conf = Path(profile) / "fonts.conf"
        conf.write_text(
            '<?xml version="1.0"?><fontconfig><include ignore_missing="yes">/etc/fonts/fonts.conf</include>'
            f"<dir>{fonts}</dir><cachedir>{profile}/fc</cachedir></fontconfig>"
        )
        env["FONTCONFIG_FILE"] = str(conf)
    if libs and libs.is_dir():
        env["LD_LIBRARY_PATH"] = f"{libs}:{env.get('LD_LIBRARY_PATH', '')}".rstrip(":")
    return env


def _common() -> ModuleType:
    """The framework's lib/common.py (memfree_mb works on Linux and macOS)."""
    import importlib.util

    spec = importlib.util.spec_from_file_location("pjl_render_common", HERE / "lib" / "common.py")
    if spec is None or spec.loader is None:
        raise ImportError("lib/common.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def parent(argv: list[str]) -> int:
    """Memory check, one-at-a-time lock, then re-run as a child under capped.sh ($PJL_CAP_RENDER, default 2G)."""
    need = int(os.environ.get("PJL_MIN_FREE_MB") or 4096)
    cap = os.environ.get("PJL_CAP_RENDER") or "2G"
    avail = _common().memfree_mb()
    if avail < need:
        print(f"render.py: only {avail} MB available (< {need} MB): refusing to start", file=sys.stderr)
        return 6
    try:
        LOCK.parent.mkdir(parents=True, exist_ok=True)
        lock = LOCK.open("a")
    except OSError as e:
        print(f"render.py: cannot create or open lock file {LOCK}: {e}", file=sys.stderr)
        return 1
    with contextlib.suppress(OSError):
        LOCK.chmod(0o666)
    try:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:
        print("render.py: another render is running, waiting", file=sys.stderr, flush=True)
        fcntl.flock(lock, fcntl.LOCK_EX)
    env = dict(os.environ, PJL_RENDER_CHILD="1", CAP=cap)
    r = subprocess.run([str(HERE / "capped.sh"), sys.executable, str(Path(__file__).resolve()), *argv], env=env, check=False)
    if r.returncode in (137, -9):
        print(f"render.py: killed by the {cap} memory cap", file=sys.stderr)
    lock.close()
    return r.returncode


class Chrome:
    """Minimal DevTools-protocol client over --remote-debugging-pipe (NUL-terminated JSON on fds 3 and 4)."""

    def __init__(self, exe: str, profile: str) -> None:
        c_in, self.w = os.pipe()  # we write commands to self.w; chrome reads fd 3
        self.r, c_out = os.pipe()  # chrome writes fd 4; we read self.r
        env = _chrome_env(profile)

        def child() -> None:
            os.dup2(c_in, 3)
            os.dup2(c_out, 4)

        self.p = subprocess.Popen(
            [
                exe,
                "--headless",
                "--no-sandbox",
                "--disable-gpu",
                "--disable-dev-shm-usage",
                "--hide-scrollbars",
                "--remote-debugging-pipe",
                f"--user-data-dir={profile}",
                "--host-resolver-rules=MAP * ~NOTFOUND",
                "--force-device-scale-factor=1",
                "--no-first-run",
                "--disable-extensions",
                "about:blank",
            ],
            env=env,
            pass_fds=(3, 4),
            preexec_fn=child,  # noqa: PLW1509  # render.py starts no threads
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        os.close(c_in)
        os.close(c_out)
        self.buf, self.n = b"", 0
        self.events: list[dict[str, Any]] = []
        self.session: str | None = None

    def _read(self, timeout: float) -> dict[str, Any]:
        import select

        end = time.monotonic() + timeout
        while b"\0" not in self.buf:
            left = end - time.monotonic()
            if left <= 0 or not select.select([self.r], [], [], left)[0]:
                raise TimeoutError("no answer from Chromium")
            d = os.read(self.r, 1 << 20)
            if not d:
                raise RuntimeError(f"Chromium exited{missing_libs()}")
            self.buf += d
        raw, self.buf = self.buf.split(b"\0", 1)
        msg: dict[str, Any] = json.loads(raw)
        return msg

    def call(
        self, method: str, params: dict[str, Any] | None = None, timeout: float = 60, session: bool = True
    ) -> dict[str, Any]:
        self.n += 1
        m: dict[str, Any] = {"id": self.n, "method": method, "params": params or {}}
        if session and self.session:
            m["sessionId"] = self.session
        os.write(self.w, json.dumps(m).encode() + b"\0")
        while True:
            r = self._read(timeout)
            if r.get("id") == self.n:
                if "error" in r:
                    raise RuntimeError(f"{method}: {r['error']}")
                result: dict[str, Any] = r.get("result", {})
                return result
            if "method" in r:
                self.events.append(r)

    def wait_event(self, name: str, timeout: float = 60) -> dict[str, Any]:
        end = time.monotonic() + timeout
        while True:
            for i, e in enumerate(self.events):
                if e["method"] == name:
                    del self.events[i]
                    return e
            self.events.extend([self._read(max(0.1, end - time.monotonic()))])
            if time.monotonic() > end:
                raise TimeoutError(name)

    def js(self, expr: str) -> Any:  # noqa: ANN401  # the JSON value of any page script
        r = self.call("Runtime.evaluate", {"expression": expr, "returnByValue": True, "awaitPromise": True})
        if "exceptionDetails" in r:
            raise RuntimeError("page script failed: " + json.dumps(r["exceptionDetails"])[:400])
        return r["result"].get("value")

    def close(self) -> None:
        with contextlib.suppress(Exception):
            self.call("Browser.close", session=False, timeout=5)
        try:
            self.p.wait(timeout=5)
        except Exception:  # noqa: BLE001  # whatever went wrong, no browser stays behind
            self.p.kill()


# page helper: all roots (document and every open/declarative shadow root), recursively
JS_ROOTS = """
const roots = (() => { const out = [document]; const walk = r => { for (const e of r.querySelectorAll('*'))
  if (e.shadowRoot) { out.push(e.shadowRoot); walk(e.shadowRoot); } }; walk(document); return out; })();
"""


def freeze_js(t: float) -> str:
    return (
        "(()=>{"
        + JS_ROOTS
        + f"""
const t = {t};
for (const r of roots) for (const s of r.querySelectorAll('svg')) {{ try {{ s.pauseAnimations(); s.setCurrentTime(t); }} catch (e) {{}} }}
let n = 0; const seen = new Set();
for (const r of roots) for (const an of (r.getAnimations ? r.getAnimations({{subtree: true}}) : [])) {{
  if (seen.has(an)) continue; seen.add(an); an.pause(); an.currentTime = t * 1000; n++; }}
return n; }})()"""  # noqa: E501
    )


OPEN_DETAILS_JS = (
    "(() => { let n = 0; const walk = r => { r.querySelectorAll('details').forEach(d => { d.open = true; n++; });"
    " r.querySelectorAll('*').forEach(e => { if (e.shadowRoot) walk(e.shadowRoot); }); }; walk(document); return n; })()"
)


def select_js(css: str) -> str:
    return (
        "(()=>{"
        + JS_ROOTS
        + f"""
const out = []; const seen = new Set();
for (const r of roots) for (const e of r.querySelectorAll({json.dumps(css)})) {{
  if (seen.has(e)) continue; seen.add(e);
  const b = e.getBoundingClientRect(); if (b.width < 2 || b.height < 2) continue;
  let id = '', x = e; while (x && !id) {{ id = x.id || ''; x = x.parentElement || (x.getRootNode() && x.getRootNode().host); }}
  out.push({{tag: e.tagName.toLowerCase(), id, x: b.left + scrollX, y: b.top + scrollY, w: b.width, h: b.height}}); }}
return out; }})()"""
    )


def find_placeholders(doc: str) -> list[str]:
    """Return deduplicated unfilled template placeholders found in HTML text, title, or template example markers."""
    stripped = _CODE_BLOCKS.sub("", _IGNORED_BLOCKS.sub("", doc))
    hits: list[str] = []

    def add(tok: str) -> None:
        tok = re.sub(r"\s+", " ", tok).strip()
        if tok and tok not in hits:
            hits.append(tok)

    for m in _TEMPLATE_COMMENT.finditer(stripped):
        add(m.group(0))
    no_comments = re.sub(r"<!--.*?-->", "", stripped, flags=re.S)
    text = html.unescape(re.sub(r"<[^>]+>", " ", no_comments))
    for rx in _PLACEHOLDER_PATTERNS:
        for m in rx.finditer(text):
            add(m.group(0))
    return hits[:20]


def clear_output(out: Path) -> int:
    """Remove generated tiles (page_*.png, el_*.png, contact_sheet.png) left in out by an earlier render; other files kept."""
    removed = 0
    for pattern in ("page_*.png", "el_*.png", "contact_sheet.png"):
        for f in out.glob(pattern):
            if f.is_file() or f.is_symlink():
                f.unlink()
                removed += 1
    return removed


def shot(ch: Chrome, path: Path, x: float, y: float, w: float, h: float) -> None:
    r = ch.call(
        "Page.captureScreenshot",
        {"format": "png", "captureBeyondViewport": True, "clip": {"x": x, "y": y, "width": w, "height": h, "scale": 1}},
    )
    Path(path).write_bytes(base64.b64decode(r["data"]))


def contact_sheet_html(page: Path, out: Path, files: Sequence[str], summary: Mapping[str, Any]) -> str:
    """Build a local HTML grid page that tiles rendered PNGs with filename labels."""
    cols = min(3, max(1, len(files)))
    badges = [f"{summary['width']}px" + (" (phone)" if summary.get("phone") else "")]
    badges.append("dark" if summary.get("dark") else "light")
    if summary.get("page_height"):
        badges.append(f"scroll {summary.get('scroll_width', summary['width'])}×{summary['page_height']}px")
    badges.append(f"{len(files)} image{'s' if len(files) != 1 else ''}")
    overflow = ' <span class="badge bad">horizontal overflow</span>' if summary.get("horizontal_overflow") else ""
    cards = "".join(
        f'<figure class="tile"><figcaption>{html.escape(name)}</figcaption>'
        f'<img src="{html.escape((out / name).resolve().as_uri(), quote=True)}" alt="{html.escape(name)}"></figure>'
        for name in files
    )
    meta = "".join(f'<span class="badge">{html.escape(b)}</span>' for b in badges) + overflow
    return (
        '<!doctype html><html lang="en"><head><meta charset="utf-8"><style>'
        "*{box-sizing:border-box}body{margin:0;padding:20px;background:#e8eaef;color:#1c1c1e;"
        'font:14px/1.4 system-ui,-apple-system,"Segoe UI",Roboto,sans-serif}'
        "header{display:flex;flex-wrap:wrap;align-items:center;gap:8px;margin-bottom:16px}"
        "h1{margin:0;font-size:16px;font-weight:700;margin-right:8px}"
        ".badge{background:#fff;border:1px solid #c6cad2;border-radius:99px;padding:2px 10px;font-size:12px}"
        ".badge.bad{background:#fde0e0;border-color:#c62828;color:#9b1c1c;font-weight:600}"
        f".grid{{display:grid;grid-template-columns:repeat({cols},minmax(0,1fr));gap:16px;align-items:start}}"
        ".tile{margin:0;background:#fff;border:1px solid #c6cad2;border-radius:8px;overflow:hidden}"
        ".tile figcaption{padding:6px 10px;background:#f5f6f8;border-bottom:1px solid #d5d8de;"
        "font:600 12px/1.3 ui-monospace,Menlo,Consolas,monospace;overflow-wrap:anywhere}"
        ".tile img{display:block;max-width:100%;width:auto;height:auto;margin:0 auto}"
        f"</style></head><body><header><h1>{html.escape(page.name)}</h1>{meta}</header>"
        f'<div class="grid">{cards}</div></body></html>'
    )


def _sheet_height(ch: Chrome) -> int:
    dims = ch.js(
        "({w: document.documentElement.scrollWidth, h: Math.max(document.documentElement.scrollHeight,"
        " document.body ? document.body.scrollHeight : 0)})"
    )
    return int(dims["h"])


def write_contact_sheet(ch: Chrome, profile: str, page: Path, out: Path, summary: Mapping[str, Any]) -> tuple[str, bool]:
    """Render a labeled contact sheet of summary['files'] into out/contact_sheet.png using the open Chrome session.

    Dynamically increases the grid column count up to SHEET_MAX_COLS when the sheet would exceed SHEET_MAX_HEIGHT;
    returns ("contact_sheet.png", truncated).
    """
    files = summary["files"]
    sheet_doc = Path(profile) / "contact_sheet.html"
    sheet_doc.write_text(contact_sheet_html(page, out, files, summary), encoding="utf-8")
    ch.call(
        "Emulation.setDeviceMetricsOverride",
        {"width": SHEET_WIDTH, "height": 900, "deviceScaleFactor": 1, "mobile": False},
    )
    ch.call("Emulation.setEmulatedMedia", {"features": [{"name": "prefers-color-scheme", "value": "light"}]})
    ch.events.clear()
    ch.call("Page.navigate", {"url": sheet_doc.resolve().as_uri()})
    ch.wait_event("Page.loadEventFired")
    ch.js("Promise.all([...document.images].map(i => i.complete ? 1 : new Promise(r => { i.onload = r; i.onerror = r; })))")
    cols = min(3, max(1, len(files)))
    max_cols = min(len(files), SHEET_MAX_COLS)
    height = _sheet_height(ch)
    while height > SHEET_MAX_HEIGHT and cols < max_cols:
        cols = min(max_cols, max(cols + 1, math.ceil(cols * math.sqrt(height / SHEET_MAX_HEIGHT))))
        ch.js(f"document.querySelector('.grid').style.gridTemplateColumns = 'repeat({cols}, minmax(0, 1fr))'")
        height = _sheet_height(ch)
    truncated = height > SHEET_MAX_HEIGHT
    if truncated:
        print(
            f"render.py: warning: contact_sheet.png truncated at {SHEET_MAX_HEIGHT} px "
            f"(full height {height} px across {len(files)} images)",
            file=sys.stderr,
        )
    shot(ch, out / "contact_sheet.png", 0, 0, SHEET_WIDTH, max(200, min(height, SHEET_MAX_HEIGHT)))
    return "contact_sheet.png", truncated


def _collect_events(ch: Chrome, summary: dict[str, Any]) -> None:
    for e in ch.events:
        m, p = e["method"], e.get("params", {})
        if m == "Runtime.exceptionThrown":
            summary["console_errors"].append(p["exceptionDetails"].get("text", "exception"))
        elif m == "Runtime.consoleAPICalled" and p.get("type") in ("error", "assert"):
            summary["console_errors"].append(" ".join(str(x.get("value", x.get("description", ""))) for x in p["args"]))
        elif m == "Log.entryAdded" and p["entry"].get("level") == "error":
            summary["failed_requests" if "net::" in p["entry"].get("text", "") else "console_errors"].append(
                p["entry"].get("text", "") + " " + p["entry"].get("url", "")
            )


def main(argv: list[str] | None = None) -> None:
    argv = list(sys.argv[1:] if argv is None else argv)
    a = parse_args(argv)
    if os.environ.get("PJL_RENDER_CHILD") != "1":
        sys.exit(parent(argv))
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    clear_output(out)
    page_path = Path(a.page)
    placeholders = find_placeholders(page_path.read_text(encoding="utf-8", errors="replace"))
    if placeholders:
        print(
            f"render.py: warning: unfilled template placeholder(s) in {a.page}: {', '.join(placeholders)}",
            file=sys.stderr,
        )
    url = page_path.resolve().as_uri()
    summary: dict[str, Any] = {
        "page": str(a.page),
        "out": str(out),
        "width": a.width,
        "dark": a.dark,
        "phone": a.phone,
        "files": [],
        "console_errors": [],
        "failed_requests": [],
        "unfilled_placeholders": placeholders,
    }
    with tempfile.TemporaryDirectory(prefix="pjl-render-") as profile:
        ch = Chrome(find_chrome(), profile)
        try:
            tid = ch.call("Target.createTarget", {"url": "about:blank"}, session=False)["targetId"]
            ch.session = ch.call("Target.attachToTarget", {"targetId": tid, "flatten": True}, session=False)["sessionId"]
            for m in ("Page.enable", "Runtime.enable", "Log.enable", "Network.enable"):
                ch.call(m)
            ch.call(
                "Emulation.setDeviceMetricsOverride", {"width": a.width, "height": 900, "deviceScaleFactor": 1, "mobile": False}
            )
            ch.call(
                "Emulation.setEmulatedMedia",
                {"features": [{"name": "prefers-color-scheme", "value": "dark" if a.dark else "light"}]},
            )
            ch.events.clear()
            ch.call("Page.navigate", {"url": url})
            ch.wait_event("Page.loadEventFired")
            ch.js("document.fonts.ready.then(() => 1)")
            if a.open_details:
                ch.js(OPEN_DETAILS_JS)
            time.sleep(0.3)
            dims = ch.js(
                "({w: document.documentElement.scrollWidth, h: Math.max(document.documentElement.scrollHeight,"
                " document.body ? document.body.scrollHeight : 0)})"
            )
            summary["page_height"] = dims["h"]
            summary["scroll_width"] = dims["w"]
            summary["horizontal_overflow"] = dims["w"] > a.width
            times = a.at or [None]
            for t in times:
                tag = "" if t is None else f"t{t:g}"
                if t is not None:
                    ch.js(freeze_js(t))
                    time.sleep(0.15)
                n, y, i = dims["h"], 0, 0
                while y < n:
                    i += 1
                    h = min(TILE, n - y)
                    f = out / (f"page_{tag + '_' if tag else ''}{i:02d}.png")
                    shot(ch, f, 0, y, a.width, h)
                    summary["files"].append(f.name)
                    y += h
                if a.select:
                    for k, e in enumerate(ch.js(select_js(a.select)), 1):
                        ident = re.sub(r"[^A-Za-z0-9_-]", "_", e["id"]) or f"n{k}"
                        f = out / f"el_{k:02d}_{e['tag']}_{ident}{'_' + tag if tag else ''}.png"
                        shot(ch, f, e["x"], e["y"], min(e["w"], dims["w"]), min(e["h"], 8000))
                        summary["files"].append(f.name)
            _collect_events(ch, summary)
            if a.contact_sheet and summary["files"]:
                sheet_name, truncated = write_contact_sheet(ch, profile, page_path, out, summary)
                summary["contact_sheet"] = sheet_name
                if truncated:
                    summary["contact_sheet_truncated"] = True
        finally:
            ch.close()
    print(json.dumps(summary))


if __name__ == "__main__":
    main()
