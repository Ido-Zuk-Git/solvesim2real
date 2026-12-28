"""Shared, framework-neutral registry code (stdlib only): load benchmarks, progress records and framework manifests;
validate them; derive counters and the status of each simulation.  Used by tools/validate.py, tools/track_prs.py
and site/build.py.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
SLUG_RE = re.compile(r"[^A-Za-z0-9._-]+")
PRIVATE_PATH_RE = re.compile(r"(/home/[^/\s]+|/Users/[^/\s]+|[A-Za-z]:\\Users\\[^\\\s]+)")
# Credentials that must never be published: kind -> pattern.  The same table is in frameworks/physicist-judge-loop/lib/leaks.py,
# which works in a workspace without this repository (tests/test_repo.py keeps the two equal).
SECRETS = {
    "GitHub token": r"gh[pousr]_[A-Za-z0-9]{36,}|github_pat_[A-Za-z0-9_]{50,}",
    "GitLab token": r"glpat-[A-Za-z0-9_-]{20,}",
    "Anthropic API key": r"sk-ant-[A-Za-z0-9_-]{20,}",
    "OpenAI API key": r"sk-(?:proj|svcacct|admin)-[A-Za-z0-9_-]{20,}|sk-[A-Za-z0-9]{40,}",
    "Hugging Face token": r"hf_[A-Za-z0-9]{30,}",
    "Google API key": r"AIza[A-Za-z0-9_-]{35}",
    "AWS access key": r"(?:AKIA|ASIA)[A-Z0-9]{16}",
    "Slack token": r"xox[abeoprs]-[A-Za-z0-9-]{10,}",
    "NVIDIA API key": r"nvapi-[A-Za-z0-9_-]{40,}",
    "Weights & Biases key": r"WANDB_API_KEY[\"']?\s*[=:]\s*[\"']?[A-Za-z0-9_-]{40,}",
    "bearer token": r"[Bb]earer\s+[A-Za-z0-9._~+/-]{30,}",
    "private key": r"-----BEGIN (?:[A-Z0-9]+ )*PRIVATE KEY-----",
}
SECRET_RE = {k: re.compile("(?:" + v + r")(?![A-Za-z0-9_-])") for k, v in SECRETS.items()}
MAX_RECORD_MB = 1  # one progress record
MAX_FILE_MB = 3  # one file in a results folder
MAX_RUN_MB = 20  # one results folder in total
FORBIDDEN = [  # (regex on the path inside a results folder, why)
    (r"(^|/)runs/", "raw runs (clones, logs) are not committed; link them in LINKS.md"),
    (r"(^|/)logs/", "agent transcripts are not committed; only launches.jsonl"),
    (r"\.(mjb|mjb\.gz|npz|pkl|pt|ckpt|h5)$", "binary state logs and models are not committed; link them in LINKS.md"),
    (
        r"(^|/)(card\.html|send_card\.html|explanation_inlined\.html)$",
        "generated pages (rebuilt from the case files) are not committed",
    ),
    (r"-[0-9]{2}\.(jsonl|err|txt)$", "agent transcripts are not committed; only launches.jsonl"),
    (r"(^|/)(\.git|__pycache__)(/|$)", "not a result"),
]
RESULT_SUFFIXES = {
    ".md",
    ".txt",
    ".log",
    ".json",
    ".jsonl",
    ".csv",
    ".tsv",
    ".diff",
    ".patch",
    ".html",
    ".htm",
    ".py",
    ".sh",
    ".yaml",
    ".yml",
    ".toml",
    ".cfg",
    ".ini",
    ".xml",
    ".urdf",
    ".svg",
    ".png",
    ".jpg",
    ".jpeg",
    ".gif",
    ".webp",
    ".mp4",
}  # the file types of a results folder
# What the website may serve from its own address: types a browser never runs.  No .html (site/build.py shows a finding's
# explanation inside its page, behind a content policy), .svg only when check_svg() passes; the rest is linked on GitHub.
PUBLISH_SUFFIXES = {
    ".md",
    ".txt",
    ".json",
    ".jsonl",
    ".csv",
    ".tsv",
    ".diff",
    ".patch",
    ".py",
    ".sh",
    ".yaml",
    ".yml",
    ".png",
    ".jpg",
    ".jpeg",
    ".gif",
    ".webp",
    ".mp4",
}
AGENT_FILES = {"claude.md", "claude.local.md", "agents.md", "agent.md", "gemini.md", "skill.md", "copilot-instructions.md"}
STATUS_ORDER = ["open", "in progress", "finding verified", "PR open", "PR merged"]  # the state of a simulation
# The framework contract (frameworks/README.md): what every finding must come with.
EXPLANATION_SECTIONS = ("claim", "evidence", "unreal", "cause", "correction")  # required content, by element id (mappable)
EXPLANATION_MAX_MB = 3  # the explanation file, media inlined or referenced from the results folder
VIDEO_MAX_MB = 3  # one video in a results folder; larger ones are hosted elsewhere and given as an https URL
COST_LIMIT_PCT = 5  # shared correction standard: run time at most 5 % above the uncorrected simulator
MANIFEST_KEYS = (
    "id",
    "name",
    "version",
    "description",
    "readme",
    "workspace_dir",
    "setup",
    "entry",
    "dry_run",
    "agent_signature",
    "phases",
    "contract",
    "result_files",
    "exporter",
    "improvement",
)


def slug(case_id: object) -> str:
    """File-name form of a case id: every run of characters outside A-Z a-z 0-9 . _ - becomes one '_'."""
    s = SLUG_RE.sub("_", str(case_id)).strip("_")
    return s or "_"


def repo_key(url: object) -> str:
    """A repository URL, to compare: no letter case, no trailing slash or .git."""
    return str(url or "").strip().lower().rstrip("/").removesuffix(".git")


def known_repos(b: dict[str, Any] | None) -> set[str]:
    """The repositories a run on this benchmark may work on and send corrections to (as repo_key): the benchmark's, its
    simulator's, and any further one a maintainer listed in upstream_repos (e.g. the physics engine's)."""
    b = b or {}
    return {repo_key(u) for u in [b.get("repo"), b.get("simulator_repo"), *(b.get("upstream_repos") or [])] if u}


def starts_word(m: re.Match[str]) -> bool:
    """The match does not continue a longer word.  (Tested here, not in the pattern: a pattern that starts with fixed text
    is found ten times faster.)"""
    return not re.match(r"[A-Za-z0-9_-]", m.string[max(m.start() - 1, 0) : m.start()])


def secrets_in(text: str) -> list[tuple[int, str]]:
    """-> [(line number, kind)] of the credentials in a text; the value itself is never returned, so never printed."""
    return sorted(
        {
            (text.count("\n", 0, m.start()) + 1, kind)
            for kind, rx in SECRET_RE.items()
            for m in rx.finditer(text)
            if starts_word(m)
        }
    )


def secret_errors(where: str, text: str) -> list[str]:
    return [
        f"{where}: line {n} holds what looks like a credential ({kind}): revoke it now (once pushed it is public, also "
        "in the history), then remove it"
        for n, kind in secrets_in(text)
    ]


def load_json(p: Path) -> dict[str, Any]:
    data: dict[str, Any] = json.loads(Path(p).read_text(encoding="utf-8"))
    return data


def dump_json(p: Path, obj: object) -> None:
    Path(p).write_text(json.dumps(obj, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


# ----------------------------------------------------------------------------- a small JSON Schema subset
_TYPES = {"object": dict, "array": list, "string": str, "boolean": bool, "null": type(None)}


def _is(v: object, t: str) -> bool:
    if t == "integer":
        return isinstance(v, int) and not isinstance(v, bool)
    if t == "number":
        return isinstance(v, (int, float)) and not isinstance(v, bool)
    return isinstance(v, _TYPES[t])


def schema_errors(v: object, s: dict[str, Any], root: dict[str, Any] | None = None, path: str = "$") -> list[str]:  # noqa: C901
    """Validate v against the subset of JSON Schema used in registry/schema/: type, enum, const, pattern, minimum,
    minLength, required, properties, additionalProperties, items, oneOf/anyOf (as "any of"), $ref (#/$defs/...)."""
    root = root or s
    if "$ref" in s:
        ref = s["$ref"]
        target = root
        for part in ref.lstrip("#/").split("/"):
            target = target[part]
        return schema_errors(v, {**target, **{k: x for k, x in s.items() if k not in ("$ref", "description")}}, root, path)
    out = []
    for key in ("oneOf", "anyOf"):
        if key in s:
            alts = [schema_errors(v, a, root, path) for a in s[key]]
            if all(alts):
                return min(alts, key=len)
    if "type" in s:
        ts = s["type"] if isinstance(s["type"], list) else [s["type"]]
        if not any(_is(v, t) for t in ts):
            return [f"{path}: expected {' or '.join(ts)}, got {type(v).__name__}"]
    if "const" in s and v != s["const"]:
        out.append(f"{path}: must be {s['const']!r}")
    if "enum" in s and v not in s["enum"]:
        out.append(f"{path}: {v!r} is not one of {s['enum']}")
    # ($ also matches before a last line break in Python, unlike in JSON Schema)
    if isinstance(v, str) and "pattern" in s and (not re.search(s["pattern"], v) or v.endswith("\n")):
        out.append(f"{path}: {v!r} does not match {s['pattern']}")
    if isinstance(v, str) and len(v) < s.get("minLength", 0):
        out.append(f"{path}: must not be empty")
    if isinstance(v, (int, float)) and not isinstance(v, bool) and "minimum" in s and v < s["minimum"]:
        out.append(f"{path}: {v} < {s['minimum']}")
    if isinstance(v, dict):
        for k in s.get("required", []):
            if k not in v:
                out.append(f"{path}: missing '{k}'")
        props = s.get("properties", {})
        extra = s.get("additionalProperties", True)
        for k, x in v.items():
            if k in props:
                out += schema_errors(x, props[k], root, f"{path}.{k}")
            elif extra is False:
                out.append(f"{path}: unknown field '{k}'")
            elif isinstance(extra, dict):
                out += schema_errors(x, extra, root, f"{path}.{k}")
    if isinstance(v, list) and "items" in s:
        for i, x in enumerate(v):
            out += schema_errors(x, s["items"], root, f"{path}[{i}]")
    return out


# ----------------------------------------------------------------------------- loading
class Registry:
    def __init__(self, root: Path = ROOT, registry: Path | None = None) -> None:
        self.root = Path(root)
        self.reg = Path(registry) if registry else self.root / "registry"
        self.benchmarks: dict[str, dict[str, Any]] = {}
        self.bench_files: dict[str, Path] = {}
        self.progress: dict[tuple[str, str], dict[str, Any]] = {}
        self.progress_files: dict[tuple[str, str], Path] = {}
        self.frameworks: dict[str, dict[str, Any]] = {}
        self.removed: list[dict[str, Any]] = []
        self.removed_doc: dict[str, Any] | None = None
        self.vouched: dict[str, str] = {}  # "<benchmark>/<case slug>/<run id>" -> texts_hash() of what a maintainer has read
        self.load_errors: list[str] = []

    def load(self, progress: bool = True, frameworks: bool = True) -> Registry:
        for f in sorted((self.reg / "benchmarks").glob("*.json")):
            try:
                b = load_json(f)
            except ValueError as e:
                self.load_errors.append(f"{self.rel(f)}: not valid JSON ({e})")
                continue
            bid = str(b.get("id", f.stem))
            self.benchmarks[bid], self.bench_files[bid] = b, f
        rf = self.reg / "removed.json"  # optional: benchmarks taken out of the registry (e.g. saturated)
        if rf.is_file():
            try:
                self.removed_doc = load_json(rf)
                self.removed = [x for x in self.removed_doc.get("benchmarks", []) if isinstance(x, dict)]
            except ValueError as e:
                self.load_errors.append(f"{self.rel(rf)}: not valid JSON ({e})")
        vf = self.reg / "vouched.json"
        if vf.is_file():
            try:
                runs = load_json(vf)["runs"]
                if not isinstance(runs, dict) or not all(re.fullmatch(r"[0-9a-f]{64}", str(x)) for x in runs.values()):
                    raise ValueError("'runs' must give a hash for each run")
                self.vouched = runs
            except (ValueError, KeyError, TypeError) as e:
                self.load_errors.append(
                    f'{self.rel(vf)}: must be {{"runs": {{"<benchmark>/<case slug>/<run id>": "<hash>", ...}}}}, '
                    f"as tools/vouch.py writes it ({e})"
                )
        if frameworks:
            for f in sorted((self.root / "frameworks").glob("*/framework.json")):
                try:
                    self.frameworks[f.parent.name] = load_json(f)
                except ValueError as e:
                    self.load_errors.append(f"{self.rel(f)}: not valid JSON ({e})")
        if progress:
            for f in sorted((self.reg / "progress").glob("*/*.json")):
                try:
                    r = load_json(f)
                except ValueError as e:
                    self.load_errors.append(f"{self.rel(f)}: not valid JSON ({e})")
                    continue
                key = (str(r.get("benchmark", f.parent.name)), str(r.get("case", f.stem)))
                self.progress[key], self.progress_files[key] = r, f
        return self

    def rel(self, p: Path) -> str:
        try:
            return str(Path(p).resolve().relative_to(self.root.resolve()))
        except ValueError:
            return str(p)

    def runs(self) -> dict[str, dict[str, Any]]:
        """Every recorded run, by its name in vouched.json."""
        return {
            f"{b}/{slug(c)}/{x.get('id')}": x
            for (b, c), r in sorted(self.progress.items())
            for x in r.get("runs") or []
            if isinstance(x, dict)
        }

    def has_read(self, name: str, run: dict[str, Any]) -> bool:
        """A maintainer has read the titles and claims of this run as they are now: an edit since then counts as unread."""
        return self.vouched.get(name) == texts_hash(run)

    def cases(self, bid: str) -> list[dict[str, Any]]:
        return (self.benchmarks.get(bid) or {}).get("cases") or []


# ----------------------------------------------------------------------------- derived values
def texts_hash(run: dict[str, Any]) -> str:
    """Of the texts of a run that tools/init_workspace.py may hand to agents: the id, title and claim of each finding."""
    texts = [[f.get("id"), f.get("title"), f.get("claim")] for f in run.get("findings") or []]
    return hashlib.sha256(json.dumps(texts).encode()).hexdigest()


NOT_A_FINDING = ("not_a_bug", "rejected", "withdrawn")  # a case examined that found no physics error to correct


def counters(record: dict[str, Any] | None) -> dict[str, int]:
    """Counters of one progress record, from the framework-neutral findings: the numbers the site shows.  A case ruled
    not a bug, rejected by the human or withdrawn is a case examined, not a finding.  Runs on the same case are not
    added up: each counter is the largest of any one run, and PRs are counted once per URL."""
    per = [_run_counters(run) for run in (record or {}).get("runs", [])]
    c = {
        k: max((x[k] for x in per), default=0)
        for k in ("findings", "examined", "verified", "corrections_approved", "corrections_verified")
    }
    c["runs"] = len(per)
    prs = {}
    for run in (record or {}).get("runs", []):
        for f in run.get("findings", []):
            if f.get("upstream_pr"):
                prs[f["upstream_pr"].get("url")] = f["upstream_pr"].get("state")
    c.update(
        prs=len(prs),
        prs_open=sum(st in ("open", None) for st in prs.values()),
        prs_merged=sum(st == "merged" for st in prs.values()),
        prs_closed=sum(st == "closed" for st in prs.values()),
    )
    return c


def _run_counters(run: dict[str, Any]) -> dict[str, int]:
    c = {"findings": 0, "examined": 0, "verified": 0, "corrections_approved": 0, "corrections_verified": 0}
    for f in run.get("findings", []):
        c["examined"] += f.get("status") in NOT_A_FINDING
        if f.get("status") in NOT_A_FINDING:
            continue
        c["findings"] += 1
        hv = f.get("human_verification") or {}
        c["verified"] += hv.get("finding_real") is True
        c["corrections_verified"] += hv.get("correction_ok") is True
        c["corrections_approved"] += (f.get("correction") or {}).get("status") == "approved"
    return c


def status(record: dict[str, Any] | None) -> str:
    """The state of a simulation (STATUS_ORDER): open, in progress, finding verified, PR open, PR merged."""
    c = counters(record)
    if not record or not c["runs"]:
        return "open"
    for label, ok in (("PR merged", c["prs_merged"]), ("PR open", c["prs_open"]), ("finding verified", c["verified"])):
        if ok:
            return label
    return "in progress"


def last_phases(record: dict[str, Any] | None) -> dict[str, dict[str, Any]]:
    """Per phase id of the latest run: its last entry."""
    runs = (record or {}).get("runs") or []
    return {ph["phase"]: ph for ph in (runs[-1].get("phases", []) if runs else [])}


def updated(record: dict[str, Any] | None) -> str | None:
    ds = [r.get("updated") or r.get("started") for r in (record or {}).get("runs", [])]
    ds = [d for d in ds if d]
    return max(ds) if ds else None


# ----------------------------------------------------------------------------- contract checks on files
_TAG_RE = re.compile(r"<([a-zA-Z][\w-]*)((?:[^>\"']|\"[^\"]*\"|'[^']*')*)>")
_ATTR_RE = re.compile(r"(?<![\w-])([a-zA-Z_:][\w:.-]*)\s*=\s*(\"[^\"]*\"|'[^']*'|[^\s\"'>]+)")
_EXTERNAL = re.compile(r"^\s*(?:[a-zA-Z][\w+.-]*:|//)")  # any scheme or protocol-relative


def check_explanation(path: Path, results_dir: Path, ids: dict[str, str] | None = None) -> list[str]:  # noqa: C901
    """The contract's explanation file: one HTML file, publishable as is.  -> problems (empty = ok).
    ids maps each required content (claim, evidence, unreal, cause, correction) to the element id that holds it."""
    out = []
    if path.suffix.lower() not in (".html", ".htm"):
        return [f"{path.name}: the explanation must be one .html file"]
    size = path.stat().st_size
    if size > EXPLANATION_MAX_MB * 1_000_000:
        out.append(f"{path.name}: {size / 1e6:.1f} MB > {EXPLANATION_MAX_MB} MB")
    doc = path.read_text(encoding="utf-8", errors="replace")
    if re.search(r"<script\b", doc, re.I):
        out.append(f"{path.name}: contains <script> (no scripts allowed)")
    if re.search(r"http-equiv", doc, re.I):  # anywhere: a tag can be hidden from the scan below, this word cannot
        out.append(f"{path.name}: <meta http-equiv> is not allowed (it can redirect or change the page's policy)")
    if re.search(r"@import\b", doc, re.I) or re.search(r"url\(\s*[\"']?\s*(?:[a-zA-Z][\w+.-]*:(?!data)|//)", doc):
        out.append(f"{path.name}: CSS loads an external resource (@import or url(...))")
    for tag, attrs in _TAG_RE.findall(doc):
        t = tag.lower()
        if t in ("iframe", "object", "embed", "base", "frame", "applet", "form", "animate", "set"):
            out.append(f"{path.name}: <{t}> is not allowed")
        for name, val in _ATTR_RE.findall(attrs):
            n, v = name.lower(), val.strip("\"'").strip()
            if n.startswith("on"):
                out.append(f"{path.name}: <{t} {n}=...>: event handlers are scripts (not allowed)")
            elif v.lower().startswith("javascript:"):
                out.append(f"{path.name}: <{t} {n}=javascript:...> is not allowed")
            elif (
                n in ("src", "poster", "data", "srcset")
                or (n == "href" and t not in ("a", "area"))
                or (n in ("href", "xlink:href") and t in ("use", "image"))
            ):
                if not v or v.startswith("#") or v.lower().startswith("data:"):
                    continue
                if _EXTERNAL.match(v):
                    out.append(
                        f"{path.name}: <{t} {n}={v[:60]}>: external request (inline the media or put it in the results folder)"
                    )
                    continue
                target = (path.parent / v.split("#")[0].split("?")[0]).resolve()
                try:
                    target.relative_to(results_dir.resolve())
                except ValueError:
                    out.append(f"{path.name}: <{t} {n}={v[:60]}>: outside the results folder")
                    continue
                if not target.is_file():
                    out.append(f"{path.name}: <{t} {n}={v[:60]}>: file not found")
                elif target.suffix.lower() == ".svg":
                    out += check_svg(target)
                elif target.suffix.lower() not in PUBLISH_SUFFIXES:
                    out.append(f"{path.name}: <{t} {n}={v[:60]}>: the website does not serve this file type")
    ids = ids or {k: k for k in EXPLANATION_SECTIONS}
    have = set(re.findall(r"\bid\s*=\s*[\"']?([\w.-]+)", doc))
    for k in EXPLANATION_SECTIONS:
        if ids.get(k, k) not in have:
            out.append(f'{path.name}: lacks the {k!r} content (an element with id="{ids.get(k, k)}")')
    return out


def check_svg(path: Path) -> list[str]:
    """An SVG opened on its own page runs its scripts: only a plain drawing passes.  -> problems (empty = ok)."""
    data = path.read_bytes()

    def bad(why: str) -> list[str]:
        return [f"{path.name}: {why} (an SVG must be a plain drawing; or use a PNG)"]

    try:
        text = data.decode("utf-8-sig")
    except UnicodeDecodeError:
        return bad("not UTF-8")
    enc = re.match(r"\s*<\?xml[^>]*\bencoding\s*=\s*[\"']([^\"']+)", text)
    if enc and enc.group(1).lower() not in ("utf-8", "utf8", "us-ascii", "ascii"):
        return bad(f"encoding {enc.group(1)}")
    if re.search(r"<!ENTITY|<\?xml-stylesheet", text, re.I):
        return bad("an entity or a stylesheet instruction")
    if re.search(r"@import\b", text, re.I) or re.search(r"url\(\s*[\"']?\s*(?!#|data:|[\"'\s])", text, re.I):
        return bad("loads an external resource")
    try:
        root = ET.fromstring(text)  # noqa: S314  # entities, the way to attack this parser, are refused above
    except (ET.ParseError, ValueError):  # ValueError: a declaration this Python cannot decode
        return bad("not well-formed XML")
    for el in root.iter():
        ns, _, tag = str(el.tag).rpartition("}")
        tag = tag.lower()
        if (
            "xhtml" in ns.lower()
            or tag in ("script", "foreignobject", "handler", "listener", "iframe", "object", "embed", "set")
            or tag.startswith("animate")
        ):
            return bad(f"<{tag}> is not allowed")
        for name, val in el.attrib.items():
            k, v = name.rpartition("}")[2].lower(), val.strip().lower()
            if k.startswith("on"):
                return bad(f"{k}=... is a script")
            if k in ("href", "src") and not (
                v.startswith(("#", "data:image/png", "data:image/jpeg")) or (tag == "a" and v.startswith("https://"))
            ):
                return bad(f"{k} to another resource")
    return []


def check_video(path: Path) -> list[str]:
    """The contract's before/after videos in a results folder: mp4 (H.264), at most VIDEO_MAX_MB."""
    out = []
    if path.suffix.lower() != ".mp4":
        return [f"{path.name}: videos must be .mp4 (H.264)"]
    size = path.stat().st_size
    if size > VIDEO_MAX_MB * 1_000_000:
        out.append(
            f"{path.name}: {size / 1e6:.1f} MB > {VIDEO_MAX_MB} MB in the repository; host it elsewhere and give the https URL"
        )
    data = path.read_bytes()[: VIDEO_MAX_MB * 2_000_000]
    if b"ftyp" not in data[:64]:
        out.append(f"{path.name}: not an MP4 file")
    elif b"avc1" not in data and b"avc3" not in data:
        out.append(f"{path.name}: not H.264 (no avc1 sample entry); encode with libx264 -pix_fmt yuv420p")
    return out


# ----------------------------------------------------------------------------- validation
def check_contributed_paths(root: Path) -> list[str]:
    """The files under contributions/ and registry/progress/, by name and kind: regular files in their place, of the allowed
    types, that no other system or agent treats specially.  -> errors."""
    errors: list[str] = []
    seen: dict[str, str] = {}
    for top in ("contributions", "registry/progress"):
        for d, dirs, files in os.walk(root / top):  # links are listed, not followed
            for name in sorted(dirs + files):
                p = Path(d) / name
                rel = p.relative_to(root).as_posix()
                parts = rel.split("/")
                if name == ".DS_Store":  # made by the macOS Finder in a checkout, git-ignored
                    continue
                if p.is_symlink():
                    errors.append(f"{rel}: a symbolic link (its target would be published): commit the file itself")
                    continue
                if seen.setdefault(rel.lower(), rel) != rel:
                    errors.append(
                        f"{rel}: differs from {seen[rel.lower()]} only in letter case (one overwrites the other on "
                        "macOS and Windows)"
                    )
                if name.startswith("."):
                    errors.append(f"{rel}: a hidden file or folder is not a result")
                elif not name.isprintable() or re.search(r'[\\:*?"<>|]', name):
                    errors.append(f"{rel!r}: a character that some systems do not allow in a file name")
                elif name.lower() in AGENT_FILES:
                    errors.append(f"{rel}: coding agents read a file of this name as instructions; rename it")
                if name in dirs or rel == "contributions/README.md":
                    continue
                if top == "registry/progress":
                    if len(parts) != 4 or p.suffix != ".json":
                        errors.append(f"{rel}: only registry/progress/<benchmark>/<case slug>.json belongs here")
                elif len(parts) < 5:
                    errors.append(f"{rel}: results go in contributions/<benchmark>/<case slug>/<run id>/")
                elif p.suffix.lower() not in RESULT_SUFFIXES and not any(
                    re.search(rx, "/".join(parts[4:])) for rx, _ in FORBIDDEN
                ):
                    errors.append(
                        f"{rel}: file type {p.suffix or '(none)'} is not a result; host it elsewhere and link it in LINKS.md"
                    )
    return errors


def _schema(name: str) -> dict[str, Any]:
    return load_json(ROOT / "registry" / "schema" / f"{name}.schema.json")


def check_manifest(reg: Registry, fid: str, m: dict[str, Any]) -> list[str]:  # noqa: C901
    """The framework contract, as far as a manifest can show it."""
    f, errors = f"frameworks/{fid}/framework.json", []
    for k in MANIFEST_KEYS:
        if not m.get(k):
            errors.append(f"{f}: missing '{k}' (framework contract: frameworks/README.md)")
    if m.get("id") != fid:
        errors.append(f"{f}: id {m.get('id')!r} must equal the folder name {fid!r}")
    phases = {p.get("id"): p for p in m.get("phases") or []}
    if len(phases) != len(m.get("phases") or []):
        errors.append(f"{f}: duplicate phase ids")
    for pid, p in phases.items():
        if p.get("actor", "agent") not in ("agent", "human"):
            errors.append(f"{f}: phase {pid}: actor must be agent or human")
    slots = m.get("agent_signature") or []
    for s in slots:
        for k in ("id", "label", "does", "launched_by"):
            if not s.get(k):
                errors.append(f"{f}: agent_signature slot {s.get('id')}: missing '{k}'")
        if s.get("launched_by") not in ("framework", "user"):
            errors.append(f"{f}: agent_signature slot {s.get('id')}: launched_by must be framework or user")
        if s.get("phase") and s["phase"] not in phases:
            errors.append(f"{f}: agent_signature slot {s.get('id')}: phase {s['phase']!r} is not declared")
    c = m.get("contract") or {}
    ex = c.get("explanation") or {}
    for k in EXPLANATION_SECTIONS:
        if k not in (ex.get("sections") or {}):
            errors.append(f"{f}: contract.explanation.sections lacks {k!r} (the element id holding it)")
    if not ex.get("file"):
        errors.append(f"{f}: contract.explanation.file missing (where the explanation is, per finding)")
    if not (c.get("videos") or {}).get("made_with_correction"):
        errors.append(f"{f}: contract.videos.made_with_correction missing (the before/after video made with the correction)")
    hv = c.get("human_verification") or {}
    for k in ("finding", "correction"):
        pid = hv.get(k)
        if not pid or (phases.get(pid) or {}).get("actor") != "human":
            errors.append(f"{f}: contract.human_verification.{k} must name a phase with actor human")
    imp = m.get("improvement") or {}
    for k in ("command", "collects", "issue"):
        if not imp.get(k):
            errors.append(f"{f}: improvement.{k} missing (the framework must ask for improvements at the end of a run)")
    if (reg.root / "frameworks" / fid / "proposals").exists():
        errors.append(f"frameworks/{fid}/proposals: an improvement proposal is a GitHub issue, not a file here (CONTRIBUTING.md)")
    if m.get("readme") and not (reg.root / "frameworks" / fid / m["readme"]).is_file():
        errors.append(f"{f}: readme {m['readme']} not found")
    if m.get("simulator_agnostic") is not True:
        errors.append(
            f"{f}: 'simulator_agnostic' must be true (framework contract: a framework's core assumes no "
            f"simulator or engine; it is pointed at a simulation)"
        )
    for x in m.get("examples") or []:
        if not (isinstance(x, dict) and x.get("path") and x.get("note")):
            errors.append(f"{f}: examples: each entry needs 'path' and 'note'")
        elif not (reg.root / "frameworks" / fid / x["path"]).is_dir() or not x["path"].startswith(LINT_EXEMPT_DIRS[0] + "/"):
            errors.append(f"{f}: examples: {x['path']} must be a folder under frameworks/{fid}/{LINT_EXEMPT_DIRS[0]}/")
    return errors


# ---- simulator-agnostic core: words that tie a framework's core files to one simulator, scene, machine or agent.
# The examples/ folder (labelled example output for one simulation) and blocks between <!-- example --> and
# <!-- /example --> in .md / .html files are exempt; so is the manifest's "examples" key.
LINT_EXEMPT_DIRS = ("examples",)
LINT_TERMS = {
    "simulator": r"robosuite|mujoco|mjcf|mjb|mj_\w+|mjdata|mjmodel|mjx|isaac\w*|physx|omniverse|omnigibson|sapien|maniskill"
    r"|dm_control|pybullet|bullet|drake|gazebo|brax|osmesa|egl|base\.xml|solref|solimp|impratio|noslip"
    r"|condim|elliptic|pyramidal|libero\w*|robocasa\w*|robodojo|behavior-1k|vlabench|robocurve",
    "scene": r"cubes?|cube_\w+|grippers?|panda|franka|fingers?|finger_\w+|lift|lifting|lifted|grasp\w*|\d+ seeds"
    r"|seeds \d+",
    "machine": r"wsl|systemd-run|\d+ ?GB of RAM|\d+ ?GB RAM|ms-playwright|chromium|/tmp/\S*|\buv\b|x86_64",
    "agent": r"claude\w*|codex|subagents?|run_in_background|todowrite|opus|sonnet|bash tool|task tool",
}
_LINT_RE = {k: re.compile(r"(?<![\w-])(?:" + v + r")(?![\w-])", re.I) for k, v in LINT_TERMS.items()}
_EXAMPLE_BLOCK = re.compile(r"<!--\s*example\b.*?-->.*?<!--\s*/example\s*-->", re.S | re.I)


def lint_core(fw_dir: Path) -> list[tuple[str, int, str, str, str]]:
    """Words in a framework's core files that tie it to one simulator, scene, machine or agent
    -> [(file relative to fw_dir, line, kind, word, line text)].  "agent" words are checked in instruction files
    (.md) only: the tools that start agents name the agent programs they support."""
    hits = []
    for f in sorted(fw_dir.rglob("*")):
        rel = f.relative_to(fw_dir)
        if (
            not f.is_file()
            or rel.parts[0] in LINT_EXEMPT_DIRS
            or "__pycache__" in rel.parts
            or f.suffix not in (".md", ".py", ".json", ".html", ".sh", "")
        ):
            continue
        text = f.read_text(encoding="utf-8", errors="replace")
        if f.suffix == ".json":
            try:
                obj = json.loads(text)
                obj.pop("examples", None)
                text = json.dumps(obj, indent=1, ensure_ascii=False)
            except ValueError:
                pass
        if f.suffix in (".md", ".html"):  # blank the marked example blocks, keeping line numbers
            text = _EXAMPLE_BLOCK.sub(lambda m_: "\n" * m_.group(0).count("\n"), text)
        for i, line in enumerate(text.splitlines(), 1):
            for kind, rx in _LINT_RE.items():
                if kind == "agent" and f.suffix != ".md":
                    continue
                for m_ in rx.finditer(line):
                    hits.append((str(rel), i, kind, m_.group(0), line.strip()))
    return hits


# The labels a benchmark can have (activity.status), first to suggest first (registry/README.md, Priority).
PRIORITY = {
    "active": "upstream has recent commits and merges corrections from outside",
    "internal_activity": "upstream has recent commits, but no merged outside correction was found",
    "dormant": "no recent commits or merges upstream: a correction may wait for months",
}


def by_priority(reg: Registry) -> dict[str, list[str]]:
    """-> {label: its benchmark ids}, in the order to suggest them; labels without a benchmark are left out."""
    groups = {k: sorted(b for b, x in reg.benchmarks.items() if x["activity"]["status"] == k) for k in PRIORITY}
    return {k: ids for k, ids in groups.items() if ids}


def validate(reg: Registry) -> tuple[list[str], list[str]]:  # noqa: C901
    """-> (errors, warnings) for benchmarks, framework manifests, progress records and results folders."""
    errors, warnings = list(reg.load_errors), []
    bs, ps = _schema("benchmark"), _schema("progress")
    if getattr(reg, "removed_doc", None) is not None:
        errors += [f"registry/removed.json: {e}" for e in schema_errors(reg.removed_doc, _schema("removed"))]
        for x in reg.removed:
            if x.get("id") in reg.benchmarks:
                errors.append(
                    f"registry/removed.json: {x.get('id')} is listed as removed but registry/benchmarks/{x.get('id')}.json exists"
                )
    for x in reg.removed if getattr(reg, "removed_doc", None) is not None else []:
        errors += [f"registry/removed.json {x.get('id')}: {e}" for e in _https_errors(x)]
    for bid, b in reg.benchmarks.items():
        f = reg.rel(reg.bench_files[bid])
        errors += [f"{f}: {e}" for e in _https_errors(b)]
        errors += [f"{f}: saturation.{e}" for e in _https_errors(b.get("saturation") or {}, ("source",))]
        for c in b.get("cases") or []:
            errors += [f"{f} case {c.get('id')}: {e}" for e in _https_errors(c, ("link",))]
    for bid, b in reg.benchmarks.items():
        f = reg.rel(reg.bench_files[bid])
        errors += [f"{f}: {e}" for e in schema_errors(b, bs)]
        if reg.bench_files[bid].stem != bid:
            errors.append(f"{f}: file name must be <id>.json ({bid}.json)")
        ids = [str(c.get("id")) for c in b.get("cases") or [] if isinstance(c, dict)]
        dup = sorted({i for i in ids if ids.count(i) > 1}) if len(ids) < 50_000 else []
        if dup:
            warnings.append(f"{f}: duplicate case ids {dup[:5]}{' ...' if len(dup) > 5 else ''} (the first one is used)")
        slugs: dict[str, str] = {}
        for i in dict.fromkeys(ids):
            if slug(i) in slugs and slugs[slug(i)] != i:
                warnings.append(f"{f}: case ids {slugs[slug(i)]!r} and {i!r} share the file name {slug(i)}.json")
            slugs[slug(i)] = i
        if isinstance(b.get("n_cases"), int) and b["n_cases"] != len(ids):
            warnings.append(f"{f}: n_cases {b['n_cases']} but {len(ids)} cases listed")
    for fid, m in reg.frameworks.items():
        errors += check_manifest(reg, fid, m)
    for key, r in reg.progress.items():
        pf = reg.progress_files[key]
        f = reg.rel(pf)
        size = pf.stat().st_size
        if size > MAX_RECORD_MB * 1_000_000:
            errors.append(f"{f}: {size / 1e6:.1f} MB > {MAX_RECORD_MB} MB for one progress record")
            continue
        errors += secret_errors(f, pf.read_text(encoding="utf-8"))
        es = schema_errors(r, ps)
        errors += [f"{f}: {e}" for e in es]
        if es:
            continue
        bid, cid = key
        want = reg.reg / "progress" / bid / f"{slug(cid)}.json"
        if pf.resolve() != want.resolve():
            errors.append(f"{f}: must be at {reg.rel(want)} (benchmark {bid!r}, case {cid!r})")
        if bid not in reg.benchmarks:
            errors.append(f"{f}: unknown benchmark {bid!r} (no registry/benchmarks/{bid}.json)")
            continue  # nothing else in the record can be checked against it
        if cid not in {str(c.get("id")) for c in reg.cases(bid)}:
            errors.append(f"{f}: case {cid!r} is not in registry/benchmarks/{bid}.json")
            continue
        private = PRIVATE_PATH_RE.search(pf.read_text(encoding="utf-8"))
        if private:
            errors.append(f"{f}: contains a machine-specific path ({private.group(0)}...)")
        run_ids = [x["id"] for x in r["runs"]]
        if len({x.lower() for x in run_ids}) != len(run_ids):
            errors.append(f"{f}: duplicate run ids")
        for run in r["runs"]:
            e2, w2 = _check_run(reg, f, bid, cid, run)
            errors += e2
            warnings += w2
    errors += check_contributed_paths(reg.root)
    recorded = reg.runs()
    warnings += [f"registry/vouched.json: no run {x} in registry/progress/" for x in sorted(set(reg.vouched) - set(recorded))]
    warnings += [
        f"registry/vouched.json: the finding texts of {x} changed since a maintainer read them; new runs get them again "
        "after tools/vouch.py"
        for x in sorted(reg.vouched)
        if x in recorded and not reg.has_read(x, recorded[x])
    ]
    cdir = reg.root / "contributions"
    for d in sorted(p for p in cdir.glob("*/*/*") if p.is_dir()) if cdir.is_dir() else []:
        bid, s, rid = d.parts[-3:]
        rec = next((r for (bb, cc), r in reg.progress.items() if bb == bid and slug(cc) == s), None)
        if not rec or rid not in {x["id"] for x in rec["runs"]}:
            errors.append(f"{reg.rel(d)}: no run {rid!r} in a progress record registry/progress/{bid}/{s}.json")
    return errors, warnings


def _link(reg: Registry, w: str, what: str, link: str | None, rd: str | None, errors: list[str]) -> Path | None:
    """A link in a finding: an https URL, or a path inside the run's results_dir that exists. -> the local path."""
    if not link:
        return None
    if link.startswith("https://"):
        return None
    if link.startswith(("/", "http:")) or ".." in Path(link).parts:
        errors.append(f"{w}: {what}: {link!r} must be a path relative to the repository root or an https URL")
        return None
    if not rd or not link.startswith(rd + "/"):
        errors.append(f"{w}: {what}: {link} must be inside the run's results_dir ({rd or 'not set: submit the results first'})")
        return None
    p = reg.root / link
    if not p.is_file():
        errors.append(f"{w}: {what}: {link} does not exist")
        return None
    return p


def _date(d: str | None) -> str:
    return (d or "")[:10]


def _before(a: str, b: str) -> bool:
    """a happened before b.  Two times with a UTC offset are compared as instants (a PR's UTC time against a verdict's
    local time); when either is a bare date, only a whole day earlier counts, since its time zone is unknown."""
    import datetime as _dt

    def instant(x: str) -> _dt.datetime | None:
        try:
            t = _dt.datetime.fromisoformat(x.replace("Z", "+00:00"))
        except ValueError:
            return None
        return t if len(x) > 10 and t.tzinfo else None

    ia, ib = instant(a), instant(b)
    if ia and ib:
        return ia < ib
    try:
        return _dt.date.fromisoformat(_date(a)) < _dt.date.fromisoformat(_date(b)) - _dt.timedelta(days=1)
    except ValueError:
        return False


def _check_finding(  # noqa: C901
    reg: Registry, w: str, x: dict[str, Any], rd: str | None, contract: dict[str, Any], errors: list[str], warnings: list[str]
) -> None:
    w = f"{w} finding {x['id']}"
    hv = x.get("human_verification") or {}
    real, ok = hv.get("finding_real"), hv.get("correction_ok")
    cor, pr, vids = x.get("correction") or {}, x.get("upstream_pr"), x.get("videos") or {}
    if real is not None and not hv.get("finding_date"):
        errors.append(f"{w}: human_verification.finding_date is required once finding_real is set")
    if ok is not None and not hv.get("correction_date"):
        errors.append(f"{w}: human_verification.correction_date is required once correction_ok is set")
    if ok is True and real is not True:
        errors.append(f"{w}: correction_ok needs finding_real true first")
    if ok is True and cor.get("status") != "approved":
        errors.append(f"{w}: correction_ok true needs a correction with status approved (the framework's review)")
    if hv.get("finding_date") and hv.get("correction_date") and _date(hv["correction_date"]) < _date(hv["finding_date"]):
        errors.append(f"{w}: correction verified before the finding was")
    if cor.get("status") == "approved":
        if (cor.get("review") or {}).get("outcome") != "approve":
            errors.append(f"{w}: correction approved needs review outcome approve")
        if isinstance(cor.get("cost_pct"), (int, float)) and cor["cost_pct"] > COST_LIMIT_PCT:
            errors.append(f"{w}: run-time cost {cor['cost_pct']} % is over the {COST_LIMIT_PCT} % limit")
    st = x["status"]
    expect = {
        "verified": real is True,
        "correcting": real is True,
        "rejected": real is False,
        "held": ok is False,
        "ready_to_send": ok is True,
        "awaiting_send": cor.get("status") == "approved" and ok is None,
        "sent": bool(pr),
    }
    if st in expect and not expect[st]:
        errors.append(f"{w}: status {st!r} does not match human_verification / correction / upstream_pr")
    if pr and st != "sent":
        errors.append(f"{w}: has an upstream PR, so its status must be 'sent'")
    # links: explanation, videos, other links
    ids = (contract.get("explanation") or {}).get("sections")
    ep = _link(reg, w, "explanation", x.get("explanation"), rd, errors)
    if ep and rd:
        errors += [f"{w}: explanation: {e}" for e in check_explanation(ep, reg.root / rd, ids)]
    elif (x.get("explanation") or "").startswith("https://"):
        warnings.append(f"{w}: explanation is hosted elsewhere; the website links it instead of showing it")
    for k in ("before", "after", "side_by_side"):
        vp = _link(reg, w, f"videos.{k}", vids.get(k), rd, errors)
        if vp:
            errors += [f"{w}: videos.{k}: {e}" for e in check_video(vp)]
    if vids and not (vids.get("side_by_side") or (vids.get("before") and vids.get("after"))):
        errors.append(f"{w}: videos need before and after, or side_by_side")
    for i, lk in enumerate(x.get("links") or []):
        _link(reg, w, f"links[{i}] {lk['label']}", lk["href"], rd, errors)
    if rd and real is True and not x.get("explanation"):
        errors.append(f"{w}: a verified finding in submitted results needs its explanation file (contract)")
    # the gate: no upstream PR without the human verification and the contract's results
    if pr:
        gate = []
        if real is not True or not hv.get("finding_date"):
            gate.append("finding_real true with its date")
        if ok is not True or not hv.get("correction_date"):
            gate.append("correction_ok true with its date")
        if not x.get("explanation"):
            gate.append("the explanation file")
        if vids.get("made_with") != "correction" or not (vids.get("side_by_side") or (vids.get("before") and vids.get("after"))):
            gate.append("before/after videos made with the correction")
        if not x.get("contributor"):
            gate.append("the contributor's GitHub handle")
        if gate:
            errors.append(f"{w}: an upstream PR needs, first: " + "; ".join(gate))
        if pr.get("created_at") and hv.get("correction_date") and _before(pr["created_at"], hv["correction_date"]):
            errors.append(
                f"{w}: the upstream PR was opened ({pr['created_at']}) before the human verified the "
                f"correction ({hv['correction_date']})"
            )
        if pr.get("state") == "merged" and not pr.get("merged_at"):
            errors.append(f"{w}: state merged needs merged_at")
        if pr.get("author") and x.get("contributor") and pr["author"].lower() != x["contributor"].lower():
            warnings.append(f"{w}: PR author {pr['author']} is not the contributor {x['contributor']}")


URL_FIELDS = ("url", "website", "repo", "simulator_repo", "source")  # rendered as links by the site


def _https_errors(d: dict[str, Any], fields: tuple[str, ...] = URL_FIELDS) -> list[str]:
    """Every link field the site renders into an href must be an https URL (or empty); prose stays in notes."""
    out = []
    for k in fields:
        v = d.get(k)
        if isinstance(v, str) and v and not re.match(r"^https://\S+$", v):
            out.append(f"{k}: {v[:60]!r} must be one https:// URL (put any explanation in notes)")
    return out


def _check_run(reg: Registry, f: str, bid: str, cid: str, run: dict[str, Any]) -> tuple[list[str], list[str]]:  # noqa: C901
    errors: list[str] = []
    warnings: list[str] = []
    w = f"{f} run {run['id']}"
    fw = reg.frameworks.get(run["framework"]["id"])
    if not fw:
        errors.append(f"{w}: unknown framework {run['framework']['id']!r} (no frameworks/<id>/framework.json)")
    phases = {p["id"]: p for p in (fw or {}).get("phases", [])}
    sig = {x["id"]: x for x in (fw or {}).get("agent_signature", [])}
    for sid in sig:
        sl = run["agents"].get(sid)
        if not sl:
            errors.append(f"{w}: agents.{sid}: missing (record the agent and model, or status not_run_yet)")
        elif sl["status"] == "recorded" and (not sl.get("cli") or (sl["cli"] != "human" and not sl.get("model"))):
            errors.append(f"{w}: agents.{sid}: a recorded slot needs cli and model (model may be empty only for 'human')")
    for sid in run["agents"]:
        if fw and sid not in sig:
            errors.append(f"{w}: agents.{sid}: not a slot of {fw['id']} ({list(sig)})")
    fids = [x["id"] for x in run["findings"]]
    if len({x.lower() for x in fids}) != len(fids):
        errors.append(f"{w}: duplicate finding ids")
    for i, ph in enumerate(run["phases"]):
        p = phases.get(ph["phase"])
        if fw and not p:
            errors.append(f"{w}: phases[{i}]: {ph['phase']!r} is not a phase of {fw['id']} ({list(phases)})")
        elif p and ph.get("outcome") and p.get("outcomes") and ph["outcome"] not in p["outcomes"]:
            warnings.append(f"{w}: phases[{i}] {ph['phase']}: outcome {ph['outcome']!r} not in {p['outcomes']}")
        if ph["status"] in ("done", "running") and not ph.get("agent"):
            errors.append(f"{w}: phases[{i}] {ph['phase']}: agent is required")
        if ph.get("finding") and ph["finding"] not in fids:
            errors.append(f"{w}: phases[{i}] {ph['phase']}: finding {ph['finding']!r} is not in this run")
    repos = known_repos(reg.benchmarks.get(bid))
    more = f"registry/benchmarks/{bid}.json; a maintainer can add one to its upstream_repos"
    sim_repo = (run.get("simulator") or {}).get("repo")
    if sim_repo and repo_key(sim_repo) not in repos:
        errors.append(f"{w}: simulator.repo {sim_repo} is not a repository of this benchmark ({more})")
    for x in run["findings"]:
        url = (x.get("upstream_pr") or {}).get("url")
        if url and repo_key(url.rsplit("/pull/", 1)[0]) not in repos:
            errors.append(f"{w} finding {x['id']}: the upstream PR {url} is not in a repository of this benchmark ({more})")
    rd = run.get("results_dir")
    want = f"contributions/{bid}/{slug(cid)}/{run['id']}"
    if rd and rd != want:
        errors.append(f"{w}: results_dir must be {want}")
        rd = None
    elif rd and not (reg.root / rd).is_dir():
        errors.append(f"{w}: results_dir {rd} does not exist")
        rd = None
    elif rd and not any(p.is_file() for p in (reg.root / rd).rglob("*")):
        errors.append(f"{w}: results_dir {rd} is empty (git does not keep an empty folder): set results_dir to null")
        rd = None
    for x in run["findings"]:
        _check_finding(reg, w, x, rd, (fw or {}).get("contract") or {}, errors, warnings)
    if rd:
        errors += _check_results(w, reg.root / rd, run, fw or {})
    return errors, warnings


def _check_results(w: str, d: Path, run: dict[str, Any], fw: dict[str, Any]) -> list[str]:  # noqa: C901
    errors, total = [], 0
    for p in sorted(d.rglob("*")):
        if not p.is_file():
            continue
        rel = p.relative_to(d).as_posix()
        size = p.stat().st_size
        total += size
        for rx, why in FORBIDDEN:
            if re.search(rx, rel):
                errors.append(f"{w}: {rel}: {why}")
                break
        if size > MAX_FILE_MB * 1_000_000:
            errors.append(
                f"{w}: {rel}: {size / 1e6:.1f} MB > {MAX_FILE_MB} MB per file; host it elsewhere and link it in LINKS.md"
            )
        if size <= MAX_FILE_MB * 1_000_000:  # every type: a script, or a video's metadata, can name them too
            text = p.read_text(encoding="utf-8", errors="replace")
            m = PRIVATE_PATH_RE.search(text)
            if m:
                errors.append(f"{w}: {rel}: contains a machine-specific path ({m.group(0)}...); remove it")
            errors += secret_errors(f"{w}: {rel}", text)
    if total > MAX_RUN_MB * 1_000_000:
        errors.append(f"{w}: results folder is {total / 1e6:.1f} MB > {MAX_RUN_MB} MB")
    req = fw.get("result_files") or {}

    def need(key: str, **ids: str) -> None:
        for t in req.get(key, []):
            path = t
            for k, v in ids.items():
                path = path.replace(f"<{k}>", v or "")
            if not (d / path).is_file():
                errors.append(f"{w}: results folder lacks {path} (required by {fw['id']}: result_files.{key})")

    need("run")
    for x in run["findings"]:
        hv, cor = x.get("human_verification") or {}, x.get("correction") or {}
        ids = {"finding": x["id"], "correction": cor.get("id") or ""}
        if hv.get("finding_real") is not None:
            need("finding", **ids)
        if cor and cor.get("status") != "in_progress":
            need("correction", **ids)
        if cor.get("review"):
            need("correction_reviewed", **ids)
        if hv.get("correction_ok") is not None:
            need("correction_verified", **ids)
    return errors
