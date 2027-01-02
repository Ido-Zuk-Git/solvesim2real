#!/usr/bin/env python3
"""card.py CASEDIR [--embed shadow|scoped] -> CASEDIR/card.html (one self-contained accept/reject card)
+ CASEDIR/explanation_inlined.html (the explanation with its media inlined).
card.py --fix FIXDIR [--embed ...] -> FIXDIR/send_card.html: the fix card for the human's second verification (SEND or
HOLD), shown after the Reviewer approves: the before/after video made with the fix (FIXDIR/evidence/key.mp4), the case's
explanation, the fix's diff (send.diff when the fix is in a companion repository, else fix.diff), the Reviewer's F1-F5, the cost numbers, the level and the PR text.

The explanation is embedded without an iframe, in one of two ways:
  shadow (default)  <div class="expl"><template shadowrootmode="open"><style>..</style>..body..</template><p class="note">fallback</p></div>
                    (declarative shadow DOM: the explanation's CSS cannot leak out, the card's CSS cannot leak in; a viewer
                    without support, or one that sets the card with innerHTML, shows the fallback note instead).
  scoped            the explanation's CSS is rewritten (:root/:host/html/body -> .pjl-expl, every other selector gets the
                    prefix ".pjl-expl ", @keyframes names get the prefix "pjl-") and the body sits in <div class="pjl-expl">.
                    Use it when the host that shows the card may not support shadow DOM.
Relative img/video/source/poster files inside the case directory are inlined as data URIs (images <= 2 MB, videos <= 3 MB);
all media share one size budget so that the whole card stays under 16 MB.  Only known elements, attributes and link types are
embedded (class Sanitizer).  Problems with the explanation (scripts, on*= attributes, anything else left out, external src,
<marker>/url(#..)/<use>, a stray </template>, missing section ids, the text limit) are shown as visible notes on the card,
never silently.  All of the card's own CSS is class-based (and set on .pjl-card, not on :root or
body), so the card still works inside a host page's own html/head/body.
"""  # noqa: E501  # --help prints it

import argparse
import base64
import html
import json
import re
import sys
from collections.abc import Callable, Collection
from html.parser import HTMLParser
from pathlib import Path
from typing import ClassVar

MAXVID, MAXIMG, MAXTOTAL = 12_000_000, 2_000_000, 15_000_000  # card clips, <=2 MB images, whole-card media budget (card < 16 MB)
MAXEXPLVID, MAXEXPLIMG = 3_000_000, 2_000_000  # media inside the explanation
HARD_LIMIT = 16_000_000
MISSING = '<span class="miss">missing</span>'
COST_LINE = re.compile(r"\b(?:pass|fail|undecided): run time ([+-]?\d+(?:\.\d+)?) % \(\d+ % interval")  # what cost.py prints
SECTION_IDS = ("map", "roadmap", "see", "physics", "algorithm", "gap", "alternatives", "fix", "open", "sources")
WORD_LIMIT, RUN_LIMIT = 1000, 3
IMG_MIME = {
    ".png": "image/png",
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
    ".gif": "image/gif",
    ".webp": "image/webp",
    ".svg": "image/svg+xml",
}
VID_MIME = {".mp4": "video/mp4", ".webm": "video/webm"}


def sections(path: Path) -> dict[str, str]:
    """Split a markdown file on lower-case '## name' headings -> {name: text}."""
    try:
        text = path.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return {}
    parts = re.split(r"^##[ \t]+(\w+)[ \t]*$", text, flags=re.M)
    return {parts[i].lower(): parts[i + 1].strip() for i in range(1, len(parts) - 1, 2)}


def esc(s: str) -> str:  # escape, then minimal inline markdown: `code`
    return re.sub(r"`([^`]+)`", r'<code class="c-code">\1</code>', html.escape(s or "", quote=True))


def one_raw(d: dict[str, str], k: str) -> str:
    return next((line.strip() for line in d.get(k, "").splitlines() if line.strip()), "") or "missing"


def one(d: dict[str, str], k: str) -> str:  # first non-empty line, or a visible "missing" note
    line = next((x.strip() for x in d.get(k, "").splitlines() if x.strip()), "")
    return esc(line) if line else MISSING


def block(d: dict[str, str], k: str) -> str:
    t = d.get(k, "").strip()
    return "<br>".join(esc(line.strip()) for line in t.splitlines() if line.strip()) if t else MISSING


def b64(path: Path, mime: str) -> str:
    return f"data:{mime};base64," + base64.b64encode(path.read_bytes()).decode()


class Budget:
    """Bytes (as base64) the card may still spend on embedded media.  With sticky=True (card-level clips), once one does
    not fit no later sticky one is embedded either."""

    def __init__(self, left: int) -> None:
        self.left, self.full = left, False

    def take(self, n: int, sticky: bool = False) -> bool:
        cost = n * 4 // 3
        if (sticky and self.full) or cost > self.left:
            self.full = self.full or sticky
            return False
        self.left -= cost
        return True


def video(case: Path, rel: str, label: str, bud: Budget) -> str:
    p, rel_h = case / rel, html.escape(rel)
    cap = f'<figcaption class="c-cap">{html.escape(label)}</figcaption>'
    if not p.is_file():
        return f'<figure class="c-fig">{cap}<p class="miss">video missing: {rel_h}</p></figure>'
    size, why = p.stat().st_size, ""
    if size > MAXVID:
        why = f"{size / 1e6:.1f} MB &gt; 12 MB"
    elif not bud.take(size, sticky=True):
        why = "card size limit of about 15 MB reached"
    if why:
        return f'<figure class="c-fig">{cap}<p class="note">Not embedded ({why}): <a href="{rel_h}">{rel_h}</a></p></figure>'
    return (
        f'<figure class="c-fig">{cap}<video class="c-video" controls loop muted playsinline preload="metadata" '
        f'src="{b64(p, "video/mp4")}"></video></figure>'
    )


# ----------------------------------------------------------------------------- the explanation: media
_TAG = re.compile(r"<(img|video|source)\b((?:[^>\"']|\"[^\"]*\"|'[^']*')*)>", re.I)
_ATTR = re.compile(r"(?<![\w-])(src|poster)(\s*=\s*)([\"'])(.*?)\3", re.I | re.S)


def inline_media(case: Path, doc: str, bud: Budget) -> tuple[str, list[str]]:
    """Replace relative img/video/source src and video poster by data URIs. Returns (html, [notes about files left out])."""
    notes: list[str] = []
    root = case.resolve()

    def attr_sub(tag: str) -> Callable[[re.Match[str]], str]:
        def sub(m: re.Match[str]) -> str:
            name, eq, q, val = m.group(1).lower(), m.group(2), m.group(3), m.group(4).strip()
            if name == "poster" and tag != "video":
                return m.group(0)
            if re.match(r"(data:|https?:|//|#)", val, re.I) or not val:
                return m.group(0)
            p = (case / re.split(r"[#?]", val)[0]).resolve()
            suffix = p.suffix.lower()
            kind = "image" if name == "poster" or suffix in IMG_MIME else "video" if suffix in VID_MIME else None
            if name == "poster" and suffix not in IMG_MIME:
                kind = None
            mime = (IMG_MIME if kind == "image" else VID_MIME).get(suffix) if kind else None
            if root not in p.parents or not p.is_file() or not mime:
                notes.append(f"{val} (not found, outside the case, or not an image/mp4/webm file)")
                return m.group(0)
            size, limit = p.stat().st_size, MAXEXPLIMG if kind == "image" else MAXEXPLVID
            if size > limit:
                notes.append(f"{val} ({size / 1e6:.1f} MB > {limit // 1_000_000} MB)")
                return m.group(0)
            if not bud.take(size):
                notes.append(f"{val} (card size limit reached)")
                return m.group(0)
            return f"{name}{eq}{q}{b64(p, mime)}{q}"

        return sub

    def tag_sub(m: re.Match[str]) -> str:
        tag = m.group(1).lower()
        return f"<{m.group(1)}{_ATTR.sub(attr_sub(tag), m.group(2))}>"

    return _TAG.sub(tag_sub, doc), notes


# ----------------------------------------------------------------------------- the explanation: shadow / scoped embedding
_STYLE = re.compile(r"<style\b[^>]*>.*?</style\s*>", re.I | re.S)


def split_doc(doc: str) -> tuple[list[str], str]:
    """(styles [full <style> elements], body markup) of a complete explanation page: comments, doctype, html/head/body/title
    and meta tags are removed, every <style> is kept, without attributes other than media (onload= would run)."""
    doc = re.sub(r"<!--.*?-->", "", doc, flags=re.S)
    styles = [_STYLE_OPEN.sub(_plain_style, s, count=1) for s in _STYLE.findall(doc)]
    doc = _STYLE.sub("", doc)
    doc = re.sub(r"<head\b.*?</head\s*>", "", doc, flags=re.I | re.S)
    doc = re.sub(r"<!doctype[^>]*>|</?(?:html|head|body)\b[^>]*>|<meta\b[^>]*>", "", doc, flags=re.I)
    return styles, defang(doc).strip()


_STYLE_OPEN = re.compile(r"<style\b[^>]*>", re.I)


def _plain_style(m: re.Match[str]) -> str:
    media = re.search(r"""\smedia\s*=\s*(["'])([^"'<>&]*)\1""", m.group(0), re.I)
    return f'<style media="{media.group(2)}">' if media else "<style>"


Attrs = list[tuple[str, str | None]]  # an element's attributes, as HTMLParser gives them


class Sanitizer(HTMLParser):
    """Writes markup again from what the parser understood, with only the elements, attributes and URL schemes listed here,
    so that nothing in it runs however it was written.  `removed` says what was left out: {(kind, name)}, kind "element",
    "event", "attribute" or "url"."""

    PAGE: ClassVar = {"html", "head", "body", "meta", "title", "style"}  # of the page around it; not worth a note
    CONTENT_TOO: ClassVar = {"script", "iframe", "object", "form", "style"}  # removed with what is inside
    TAGS: ClassVar = set(
        """
        a abbr address article aside b bdi bdo blockquote br caption cite code col colgroup data dd del details dfn
        div dl dt em figcaption figure footer h1 h2 h3 h4 h5 h6 header hgroup hr i img ins kbd li main mark nav ol p
        picture pre q rp rt ruby s samp section small source span strong sub summary sup table tbody td tfoot th thead
        time tr track u ul var video audio wbr center font tt math annotation maction menclose merror mfenced mfrac mi
        mmultiscripts mn mo mover mpadded mphantom mprescripts mroot mrow ms mspace msqrt mstyle msub msubsup msup
        mtable mtd mtext mtr munder munderover none semantics svg animate animatemotion animatetransform circle
        clippath defs desc ellipse filter foreignobject g image line lineargradient marker mask mpath path pattern
        polygon polyline radialgradient rect set stop switch symbol text textpath title tspan use view feblend
        fecolormatrix fecomponenttransfer fecomposite feconvolvematrix fediffuselighting fedisplacementmap
        fedistantlight fedropshadow feflood fefunca fefuncb fefuncg fefuncr fegaussianblur femerge femergenode
        femorphology feoffset fepointlight fespecularlighting fespotlight fetile feturbulence
        """.split()  # noqa: SIM905  # as text it can be read
    )
    ATTRS: ClassVar = set(
        """
        abbr align alt border cellpadding cellspacing char cite class color cols colspan controls datetime decoding
        dir disabled download face headers height hidden href hreflang id kind label lang loading loop media muted
        name nowrap open playsinline poster preload rel reversed role rowspan scope size sizes span src srclang start
        summary tabindex target title translate type valign value width autoplay itemprop accent accentunder close
        columnalign columnlines columnspacing columnspan depth dir display displaystyle encoding fence form frame
        framespacing largeop linebreak linethickness lspace mathbackground mathcolor mathsize mathvariant maxsize
        minsize movablelimits notation open rowalign rowlines rowspacing rspace scriptlevel separator separators
        stretchy subscriptshift superscriptshift symmetric voffset accumulate additive amplitude attributename
        attributetype azimuth basefrequency begin bias by calcmode clippathunits cx cy d diffuseconstant divisor dur
        dx dy edgemode elevation end exponent fill filterunits from fr fx fy gradienttransform gradientunits in in2
        intercept k1 k2 k3 k4 kernelmatrix kernelunitlength keypoints keysplines keytimes lengthadjust
        limitingconeangle markerheight markerunits markerwidth maskcontentunits maskunits max method min mode
        numoctaves offset operator order orient origin overflow path pathlength patterncontentunits patterntransform
        patternunits points pointsatx pointsaty pointsatz preservealpha preserveaspectratio primitiveunits r radius
        refx refy repeatcount repeatdur restart result rotate rx ry scale seed side slope spacing specularconstant
        specularexponent spreadmethod startoffset stddeviation stitchtiles surfacescale tablevalues targetx targety
        textlength to transform values version viewbox x x1 x2 xchannelselector y y1 y2 ychannelselector z xmlns
        xmlns:xlink xlink:href xlink:title xml:lang xml:space alignment-baseline baseline-shift clip clip-path
        clip-rule color-interpolation color-interpolation-filters cursor direction dominant-baseline fill-opacity
        fill-rule filter flood-color flood-opacity font font-family font-size font-size-adjust font-stretch font-style
        font-variant font-weight image-rendering letter-spacing lighting-color marker marker-end marker-mid
        marker-start mask mask-type opacity paint-order pointer-events shape-rendering stop-color stop-opacity stroke
        stroke-dasharray stroke-dashoffset stroke-linecap stroke-linejoin stroke-miterlimit stroke-opacity
        stroke-width style text-anchor text-decoration text-rendering transform-box transform-origin unicode-bidi
        vector-effect visibility word-spacing writing-mode
        """.split()  # noqa: SIM905  # as text it can be read
    ) - {"form"}
    URL_ATTRS: ClassVar = {"href", "src", "poster", "xlink:href", "cite"}
    SCHEMES: ClassVar = {"http", "https", "mailto"}
    ANIMATES: ClassVar = {"animate", "set", "animatemotion", "animatetransform"}

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.out: list[str] = []
        self.removed: set[tuple[str, str]] = set()
        self.skip: str | None = None
        self.ends: dict[str, int] = {}

    def run(self, markup: str) -> str:
        for t in re.findall(r"</([a-z]+)", markup, re.I):
            self.ends[t.lower()] = self.ends.get(t.lower(), 0) + 1  # an element never closed is removed without the rest
        self.feed(markup)
        self.close()
        return "".join(self.out)

    def drop(self, kind: str, name: str) -> None:
        if not (kind == "element" and name in self.PAGE):
            self.removed.add((kind, name))

    @classmethod
    def url_ok(cls, tag: str, value: str) -> bool:
        head, colon, rest = value.partition(":")
        if not colon or re.search(r"[/?#]", head):
            return True  # relative, or #id
        scheme = re.sub(r"[\x00-\x20]+", "", head).lower()  # browsers skip these characters
        return scheme in cls.SCHEMES or (
            scheme == "data" and tag != "a" and bool(re.match(r"\s*(image|video|audio)/", rest, re.I))
        )

    def start(self, tag: str, attrs: Attrs, close: str = "") -> None:
        if self.skip:
            return
        kept: list[str] = []
        seen: set[str] = set()
        for name, value in attrs:
            if name in seen:  # a browser uses the first one
                continue
            seen.add(name)
            if name.startswith("on"):
                self.drop("event", name)
            elif tag not in self.TAGS or tag in self.PAGE - {"title"}:
                pass  # the element goes anyway
            elif not (name in self.ATTRS or re.fullmatch(r"(?:data|aria)-[a-z0-9_.-]+", name)):
                self.drop("attribute", name)
            elif value is None:
                kept.append(f" {name}")
            else:
                ok = name not in self.URL_ATTRS or self.url_ok(tag, value)
                if not ok:
                    self.drop("url", re.sub(r"[\x00-\x20]+", "", value.partition(":")[0]).lower() + ":")
                kept.append(f' {name}="{html.escape(value if ok else "#")}"')
        if tag in self.ANIMATES:
            target = (dict(reversed(attrs)).get("attributename") or "").strip().lower()
            if target.startswith("on") or target.endswith("href"):  # it could set what is not allowed above
                self.drop("attribute", f"attributeName={target}")
                return
        if tag not in self.TAGS:
            self.drop("element", tag)
            if tag in self.CONTENT_TOO and not close and self.ends.get(tag):
                self.skip = tag
            return
        self.out.append(f"<{tag}{''.join(kept)}{close}>")

    def handle_starttag(self, tag: str, attrs: Attrs) -> None:
        self.start(tag, attrs)

    def handle_startendtag(self, tag: str, attrs: Attrs) -> None:
        self.start(tag, attrs, "/")

    def handle_endtag(self, tag: str) -> None:
        if tag in self.ends:
            self.ends[tag] -= 1
        if self.skip:
            if tag == self.skip:
                self.skip = None
        elif tag in self.TAGS:
            self.out.append(f"</{tag}>")

    def handle_data(self, data: str) -> None:
        if not self.skip:
            self.out.append(html.escape(data, quote=False))

    def unknown_decl(self, data: str) -> None:  # <![CDATA[text]]> in an svg
        if data.startswith("CDATA["):
            self.handle_data(data[6:])


def defang(markup: str) -> str:
    """The explanation's markup without anything that runs or that the card does not know: see Sanitizer (check_explanation
    still reports it)."""
    return Sanitizer().run(markup)


def _scope_selector(sel: str, cls: str) -> str:
    sel = sel.strip()
    root = re.compile(r"(?::root|:host(?:\([^)]*\))?|html|body)(?![\w-])", re.I)
    m = root.match(sel)
    if m:
        rest = sel[m.end() :]
        while True:  # "html body x" -> ".pjl-expl x"
            m2 = re.match(r"\s*(?:>\s*)?(?:html|body)(?![\w-])", rest, re.I)
            if not m2:
                break
            rest = rest[m2.end() :]
        return f".{cls}{rest}"
    return f".{cls} {sel}"


def _split_top(s: str, sep: str = ",") -> list[str]:
    out: list[str] = []
    cur: list[str] = []
    depth = 0
    for ch in s:
        depth += (ch in "([" and 1) or (ch in ")]" and -1) or 0
        if ch == sep and depth == 0:
            out.append("".join(cur))
            cur = []
        else:
            cur.append(ch)
    out.append("".join(cur))
    return out


def scope_css(css: str, cls: str = "pjl-expl", kf: str = "pjl-") -> str:
    """Rewrite explanation CSS so it only affects `.cls`: :root/:host/html/body -> .cls, other selectors get ".cls " in
    front, @keyframes names (and their uses in animation / animation-name) get the prefix `kf`."""
    css = re.sub(r"/\*.*?\*/", "", css, flags=re.S)
    names = set(re.findall(r"@(?:-\w+-)?keyframes\s+([\w-]+)", css))

    def decls(body: str) -> str:
        def sub(m: re.Match[str]) -> str:
            val = m.group(2)
            for n in names:
                val = re.sub(rf"(?<![\w-]){re.escape(n)}(?![\w-])", kf + n, val)
            return m.group(1) + val

        return re.sub(r"(animation(?:-name)?\s*:)([^;}]*)", sub, body) if names else body

    def walk(text: str) -> str:
        out: list[str] = []
        i = 0
        while i < len(text):
            j = text.find("{", i)
            if j < 0:
                out.append(text[i:])
                break
            head, depth, k = text[i:j].strip(), 1, j + 1
            while k < len(text) and depth:
                depth += (text[k] == "{") - (text[k] == "}")
                k += 1
            body = text[j + 1 : k - 1]
            if head.startswith("@"):
                m = re.match(r"(@(?:-\w+-)?keyframes\s+)([\w-]+)", head)
                if m:
                    out.append(f"{m.group(1)}{kf}{m.group(2)}{{{body}}}")
                elif re.match(r"@(media|supports|layer|container)\b", head):
                    out.append(f"{head}{{{walk(body)}}}")
                else:
                    out.append(f"{head}{{{body}}}")
            else:
                sels: list[str] = []
                for sel in _split_top(head):
                    s = _scope_selector(sel, cls)
                    if s not in sels:
                        sels.append(s)
                out.append(f"{','.join(sels)}{{{decls(body)}}}")
            i = k
        return "".join(out)

    return walk(css)


# ----------------------------------------------------------------------------- the explanation: checks
class Prose(HTMLParser):
    """Counts words of running prose (<p>, <li> outside figure, table, details, .claim, .meta, .eyebrow, .version,
    <small>, #map, #sources) and the longest run of prose sentences between displays (figure, .eq, table, pre, svg,
    video, img, block math)."""

    VOID: ClassVar = {"img", "br", "hr", "meta", "link", "input", "source", "wbr", "col", "area", "base", "embed", "track"}
    META_CLASSES: ClassVar = {"claim", "meta", "eyebrow", "version"}
    ABBR = r"(?<!\beq)(?<!\beqs)(?<!\bFig)(?<!\bFigs)(?<!\bSec)(?<!\bcf)(?<!\bvs)(?<!\bapprox)(?<!\bal)(?<!\bNo)(?<!\bEq)"
    SENT = re.compile(ABBR + r"[.!?][\"')\]]*\s+(?=[A-ZÀ-ÝΑ-Ω])")

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.stack: list[tuple[str, bool, bool, bool]] = []
        self.excl = self.skip = self.coll = 0
        self.cur: list[str] | None = None
        self.in_lede = False
        self.words = self.run = self.maxrun = 0

    def display(self) -> None:
        self.flush()
        self.run = 0

    def flush(self) -> None:
        if self.cur is not None:
            text = re.sub(r"\s+", " ", "".join(self.cur)).strip()
            # an unwrapped version/metadata line in the lede (e.g. "case-R01 · sim 1.5 · engine 3.3 · seed 7") is not prose
            is_version_line = self.in_lede and text.count(" · ") >= 2 and not text.endswith((".", "!", "?"))
            if text and not is_version_line:
                self.words += sum(1 for w in text.split() if re.search(r"\w", w))
                self.run += len(self.SENT.findall(text)) + 1
                self.maxrun = max(self.maxrun, self.run)
            self.cur = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        a = dict(attrs)
        if tag in self.VOID:
            if tag == "img":
                self.display()
            elif tag == "br" and self.cur is not None:
                self.cur.append(" ")
            return
        if tag in ("p", "li") and self.stack and self.stack[-1][0] == tag:
            self.handle_endtag(tag)  # implicit close
        is_disp = (
            tag in ("figure", "table", "pre", "svg", "video")
            or "eq" in (a.get("class") or "").split()
            or (tag == "math" and (a.get("display") or "").lower() == "block")
        )
        cls = (a.get("class") or "").split()
        add_excl = (
            tag in ("figure", "table", "details")
            or (a.get("id") or "") in ("map", "sources")
            or bool(self.META_CLASSES.intersection(cls))
        )  # expanders, claim/metadata lines and the notation table are not running prose
        is_skip = tag in ("math", "svg", "style", "script", "small") and not (tag == "math" and is_disp)
        if is_disp:
            self.display()
        if tag == "math" and not is_disp and self.cur is not None and not self.skip:
            self.cur.append(" x ")  # inline math counts as one word
        self.excl += add_excl
        self.skip += is_skip or (tag == "math" and is_disp)
        self.stack.append((tag, add_excl, is_disp, is_skip or (tag == "math" and is_disp)))
        if tag in ("p", "li") and not self.excl and self.cur is None and not self.skip:
            self.cur, self.coll, self.in_lede = [], len(self.stack), tag == "p" and "lede" in cls

    def handle_endtag(self, tag: str) -> None:
        if tag in self.VOID or not any(s[0] == tag for s in self.stack):
            return
        while self.stack:
            t, add_excl, is_disp, is_skip = self.stack.pop()
            if self.cur is not None and len(self.stack) + 1 == self.coll:
                self.flush()
                self.cur = None
                self.in_lede = False
            self.excl -= add_excl
            self.skip -= is_skip
            if is_disp:
                self.display()
            if t == tag:
                break

    def handle_data(self, data: str) -> None:
        if self.cur is not None and not self.skip:
            self.cur.append(data)

    def close(self) -> None:
        super().close()
        self.flush()


def text_limit(doc: str) -> tuple[int, int]:
    pr = Prose()
    pr.feed(re.sub(r"<!--.*?-->", "", doc, flags=re.S))
    pr.close()
    return pr.words, pr.maxrun


def check_explanation(doc: str) -> tuple[list[str], str, bool]:
    """Visible notes (list of plain strings) about things the explanation must not contain, plus the text-limit line."""
    d = re.sub(r"<!--.*?-->", "", doc, flags=re.S)
    notes = []
    n = len(re.findall(r"<script\b", d, re.I))
    if n:
        notes.append(f"the explanation contains {n} &lt;script&gt; element(s) (not allowed)")
    cleaner = Sanitizer()
    cleaner.run(d)

    def removed(kind: str) -> list[str]:
        return sorted(name for k, name in cleaner.removed if k == kind)

    if removed("event"):
        notes.append("event-handler attributes in the explanation: " + html.escape(", ".join(removed("event"))))
    others = [f"<{t}>" for t in removed("element") if t not in ("script", "template")] + removed("attribute") + removed("url")
    if others:
        notes.append(
            "left out of the embedded explanation (not on the card's list of allowed elements, attributes and link "
            "types): " + html.escape(", ".join(others[:20]))
        )
    ext = re.findall(r"""(?<![\w-])src\s*=\s*["']?\s*((?:https?:)?//[^"'\s>]*)""", d, re.I)
    if ext:
        notes.append("external src in the explanation (network use is not allowed): " + html.escape(", ".join(ext[:5])))
    ext_links = re.findall(r"""<link\b[^>]*\bhref\s*=\s*["']?\s*((?:https?:)?//[^"'\s>]*)""", d, re.I)
    if ext_links:
        notes.append(
            "external link resource in the explanation (network use is not allowed): " + html.escape(", ".join(ext_links[:5]))
        )
    if re.search(r"<marker\b", d, re.I) or re.search(r"url\(\s*[\"']?#", d, re.I) or re.search(r"<use\b", d, re.I):
        notes.append("the explanation uses &lt;marker&gt;, url(#id) or &lt;use&gt; (id references; draw arrowheads as paths)")
    if re.search(r"</template", d, re.I):
        notes.append("the explanation contains &lt;/template&gt; (it would break the embedding)")
    ids = set(re.findall(r"""\bid\s*=\s*["']([^"']+)["']""", d))
    missing = [s for s in SECTION_IDS if s not in ids]
    if missing:
        notes.append("section ids missing from the explanation: " + ", ".join(missing))
    words, run = text_limit(d)
    over = words > WORD_LIMIT or run > RUN_LIMIT
    return notes, f"{words} words (limit about {WORD_LIMIT}); longest run {run} sentences (limit {RUN_LIMIT})", over


def explanation(case: Path, mode: str, bud: Budget) -> tuple[str, str]:
    """-> (embedded html, notes html)"""
    p = case / "explanation.html"
    if not p.is_file():
        return '<p class="miss">missing: explanation.html was not written</p>', ""
    raw = p.read_text(encoding="utf-8", errors="replace")
    doc, skipped = inline_media(case, raw, bud)
    (case / "explanation_inlined.html").write_text(doc, encoding="utf-8")
    notes, limit, over = check_explanation(raw)
    lis = [f'<li class="bad">{n}</li>' for n in notes]
    if skipped:
        lis.append(f'<li class="note">Media not embedded: {esc("; ".join(skipped))}</li>')
    lis.append(f'<li class="{"bad" if over else "note"}">Text limit: {limit}</li>')
    notes_html = f'<ul class="c-notes">{"".join(lis)}</ul>'
    styles, body = split_doc(doc)
    if mode == "scoped":
        strip = re.compile(r"^<style[^>]*>|</style\s*>$", re.I)
        css = "".join("<style>" + scope_css(strip.sub("", s)) + "</style>" for s in styles)
        return f'<div class="expl pjl-expl">{css}{body}</div>', notes_html
    fallback = (
        '<p class="note">The embedded explanation could not be shown by this viewer (it needs declarative shadow DOM). '
        'Open explanation_inlined.html in the case directory, or build the card again with <code class="c-code">--embed '
        "scoped</code>.</p>"
    )
    return f'<div class="expl"><template shadowrootmode="open">{"".join(styles)}{body}</template>{fallback}</div>', notes_html


# ----------------------------------------------------------------------------- card parts
def evidence(d: dict[str, str], shown: Collection[str]) -> list[list[str]]:
    items = []
    for raw in d.get("evidence", "").splitlines():
        line = raw.strip()
        if not line.startswith("-"):
            continue
        f = [x.strip() for x in line.lstrip("-").strip().split("|")] + [""] * 5
        f[0] = f[0].removeprefix("evidence/")  # names are relative to evidence/; tolerate the prefix
        items.append(f[:5])
    return [i for i in items if i[0] and i[0] not in shown]


def evidence_html(case: Path, items: list[list[str]], bud: Budget) -> str:
    out = []
    for fn, typ, side, sup, what in items:
        p = case / "evidence" / fn
        rel = html.escape("evidence/" + fn)
        thumb = ""
        if not p.is_file():
            thumb = ' <span class="miss">file missing</span>'
        elif p.suffix.lower() in (".png", ".jpg", ".jpeg") and p.stat().st_size < 1_000_000 and bud.take(p.stat().st_size):
            mime = "image/png" if p.suffix.lower() == ".png" else "image/jpeg"
            thumb = f'<br><a href="{rel}"><img class="c-img" src="{b64(p, mime)}" alt="{html.escape(fn)}"></a>'
        out.append(
            f'<li class="c-li"><a href="{rel}">{html.escape(fn)}</a> &middot; {esc(typ)} &middot; {esc(side)} '
            f"&middot; supports {esc(sup)} &mdash; {esc(what)}{thumb}</li>"
        )
    return "".join(out) or f'<li class="c-li">{MISSING}</li>'


def alternatives(d: dict[str, str]) -> str:
    rows = []
    for line in d.get("alternatives", "").splitlines():
        if line.strip().startswith("-"):
            f = [x.strip() for x in line.strip().lstrip("-").split("|", 3)] + [""] * 4
            res = f[3].lower().strip(" .*_`")
            cls = "good" if res.split(" ")[0].strip(".,;:") == "refuted" else "bad"
            rows.append(
                f"<tr><td>{esc(f[0])}</td><td>{esc(f[1])}</td><td>{esc(f[2])}</td>"
                f'<td class="{cls}"><b>{esc(f[3]) or "none"}</b></td></tr>'
            )
    if not rows:
        return MISSING
    return (
        '<div class="c-scroll"><table class="c-table"><tr><th>Alternative</th><th>What we would see if true</th>'
        "<th>Test, evidence</th><th>Result</th></tr>" + "".join(rows) + "</table></div>"
    )


def parts(d: dict[str, str]) -> str:
    """The case's parts table, or "" when the section is missing or says none."""
    t = d.get("parts", "").strip()
    if not t or t.splitlines()[0].strip().lower().strip(" .*_`<>\"'") == "none":
        return ""
    rows = []
    for line in t.splitlines():
        if line.strip().startswith("-"):
            f = [x.strip() for x in line.strip().lstrip("-").split("|", 3)] + [""] * 4
            cls = "good" if f[3].lower().startswith("kept") else "bad" if f[3].lower().startswith("dropped") else "unc"
            rows.append(
                f'<tr><td>{esc(f[0])}</td><td>{esc(f[1])}</td><td>{esc(f[2])}</td><td class="{cls}"><b>{esc(f[3])}</b></td></tr>'
            )
    if not rows:
        return f'<h2 class="c-h2">Parts</h2><p>{block(d, "parts")}</p>'
    return (
        '<h2 class="c-h2">Parts</h2><div class="c-scroll"><table class="c-table"><tr><th>Part</th>'
        "<th>What the code does wrong</th><th>Where</th><th>Status</th></tr>" + "".join(rows) + "</table></div>"
    )


def sources(d: dict[str, str]) -> str:
    lis = []
    for line in d.get("sources", "").splitlines():
        if line.strip().startswith("-"):
            f = [x.strip() for x in line.strip().lstrip("-").split("|", 3)] + [""] * 4
            url = f[1]
            link = (
                f'<a href="{html.escape(url, quote=True)}" rel="noopener noreferrer">{html.escape(url)}</a>'
                if re.fullmatch(r"https?://[^\s<>\"']+", url)
                else esc(url)
            )
            lis.append(f'<li class="c-li"><b>{esc(f[0])}</b> {link} &mdash; read: {esc(f[2])} &mdash; value: {esc(f[3])}</li>')
    inner = "".join(lis) or f'<li class="c-li">{MISSING}</li>'
    return f'<h2 class="c-h2">Sources</h2><ul class="c-list">{inner}</ul>'


def sources_check(rd: dict[str, str]) -> str:
    if "sources_check" not in rd:
        return '<div class="box"><b>Sources check.</b> ' + MISSING + "</div>"
    lis = []
    for line in rd["sources_check"].splitlines():
        if line.strip().startswith("-"):
            f = [x.strip() for x in line.strip().lstrip("-").split("|", 1)] + [""]
            cls = "good" if f[1].lower().startswith("confirmed") else "bad"
            lis.append(f'<li class="c-li"><b>{esc(f[0])}</b> <span class="{cls}">{esc(f[1]) or "no result"}</span></li>')
    inner = f'<ul class="c-list">{"".join(lis)}</ul>' if lis else block(rd, "sources_check")
    return f'<div class="box"><b>Sources check (Judge).</b>{inner}</div>'


def marks(rd: dict[str, str]) -> tuple[str, str]:
    rows = {}
    for m in re.finditer(r"^\s*\|\s*(Q[1-8])\s*\|\s*(yes|no|unclear)\s*\|?([^|\n]*)", rd.get("answers", ""), re.M | re.I):
        rows[m.group(1).upper()] = (m.group(2).lower(), m.group(3).strip())
    chips, lis = [], []
    for q in ("Q1", "Q2", "Q3", "Q4", "Q5", "Q6", "Q7", "Q8"):
        ans, why = rows.get(q, ("", ""))
        good = "no" if q == "Q6" else "yes"
        cls = "na" if not ans else "unc" if ans == "unclear" else "good" if ans == good else "bad"
        sym = {"yes": "✓", "no": "✗", "unclear": "?"}.get(ans, "–")
        tip = html.escape(f"{q} {ans or 'missing'}: {why}", quote=True)
        chips.append(f'<span class="mark {cls}" title="{tip}">{q} {sym}</span>')
        lis.append(f'<li class="c-li {cls}"><b>{q} {ans or "missing"}</b> {esc(why)}</li>')
    return "".join(chips), "".join(lis)


DIFF_MAX = 200


def diff_block(p: Path, name: str) -> str:
    """A unified diff file as coloured HTML (first DIFF_MAX lines)."""
    if not p.is_file():
        return f'<p class="miss">{html.escape(name)} missing</p>'
    lines = p.read_text(encoding="utf-8", errors="replace").splitlines()
    out: list[str] = []
    cur: str | None = None
    shown, hunk = lines[:DIFF_MAX], False

    def close() -> None:
        if cur is not None:
            out.append("</pre>")

    for ln in shown:
        m = re.match(r"diff --git a/(.*?) b/(.*)$", ln)
        if m or cur is None:
            close()
            cur, hunk = (m.group(2) if m else ""), False
            out.append(
                (f'<h3 class="c-h3"><code class="c-code">{html.escape(cur)}</code></h3>' if m else "")
                + '<pre class="c-diff" tabindex="0">'
            )
            if m:
                continue
        if not hunk and re.match(r"(index |--- |\+\+\+ |new file mode|deleted file mode|similarity |rename )", ln):
            continue
        hunk = hunk or ln.startswith("@@")
        cls = "h" if ln.startswith("@@") else "a" if ln.startswith("+") else "d" if ln.startswith("-") else "n"
        out.append(f'<span class="dl {cls}">{html.escape(ln) or " "}</span>')
    close()
    hidden = len(lines) - len(shown)
    more = (
        (
            f'<p class="note">{hidden} more diff lines are not shown (first {DIFF_MAX} of {len(lines)}); '
            f"see {html.escape(name)}.</p>"
        )
        if hidden > 0
        else ""
    )
    return "".join(out) + more if out else f'<p class="miss">{html.escape(name)} is empty</p>'


def demo_section(case: Path, cd: dict[str, str]) -> str:
    """ "Proposed correction": the case's plain-words demo-correction field (first heading containing 'demo' or 'correction',
    if any) and demo.diff as a coloured unified diff (first DIFF_MAX lines)."""
    key = (
        "demo_correction"
        if "demo_correction" in cd
        else next((k for k in cd if "demo" in k.lower() or "correction" in k.lower()), None)
    )
    desc = f'<p class="c-desc">{block(cd, key)}</p>' if key and cd[key].strip() else ""
    diff = diff_block(case / "demo.diff", "demo.diff in the case directory")
    return (
        '<div class="prop"><h2 class="c-h2 c-hp">Proposed correction (used for the corrected video)</h2>'
        + desc
        + diff
        + '<p class="ask"><b>You are asked two things: is this a real simulator bug, and is this correction an acceptable '
        "base for the general fix?</b></p></div>"
    )


CSS = """.pjl-card{--bg:#fff;--fg:#1c1c1e;--mut:#6b6b70;--bd:#d5d5da;--card:#f5f5f7;--good:#17803d;--bad:#c62828;--unc:#9a6a00;--addbg:#dcf5e3;--delbg:#fde0e0;--hbg:#e6eaf5;
background:var(--bg);color:var(--fg);font:15px/1.45 system-ui,-apple-system,"Segoe UI",Roboto,sans-serif;overflow-wrap:anywhere}
@media(prefers-color-scheme:dark){.pjl-card{--bg:#18181b;--fg:#ececf0;--mut:#9a9aa3;--bd:#3a3a42;--card:#222227;--good:#4cc27a;--bad:#ff7b72;--unc:#e3b341;--addbg:#12351f;--delbg:#43191c;--hbg:#27304a}}
.pjl-card .c-wrap{max-width:1000px;width:100%;margin:0 auto;padding:16px;box-sizing:border-box}
.pjl-card .c-h1{font-size:1.35rem;margin:.3em 0}
.pjl-card .c-h2{font-size:.8rem;text-transform:uppercase;letter-spacing:.05em;color:var(--mut);margin:1.4em 0 .4em}
.pjl-card .c-code{font-family:ui-monospace,Menlo,Consolas,monospace;background:var(--card);padding:0 .25em;border-radius:3px}
.pjl-card .meta{color:var(--mut);overflow-wrap:anywhere}.pjl-card .chip{border:1px solid var(--bd);border-radius:99px;padding:0 .6em;margin-left:.4em;font-size:.85em}
.pjl-card .vids{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1fr);gap:12px;margin-top:12px}
@media(max-width:700px){.pjl-card .vids{grid-template-columns:minmax(0,1fr)}}
.pjl-card .vids.one{grid-template-columns:minmax(0,1fr)}
.pjl-card .c-fig{margin:0;min-width:0}.pjl-card .c-cap{font-weight:600;margin-bottom:4px}
.pjl-card .c-video{display:block;width:100%;max-width:100%;background:#000;border-radius:6px}
.pjl-card .note,.pjl-card .miss{color:var(--unc);font-style:italic}
.pjl-card .c-details{margin-top:10px}.pjl-card .c-details>summary{cursor:pointer}
.pjl-card .c-li{margin:.4em 0}.pjl-card .c-list{padding-left:1.2em}
.pjl-card .c-img{max-width:min(240px,100%);max-height:160px;height:auto;border:1px solid var(--bd);border-radius:4px;margin-top:4px}
.pjl-card .expl{border:1px solid var(--bd);border-radius:6px;overflow-x:auto;max-width:100%}
.pjl-card .pjl-expl{overflow-wrap:normal}
.pjl-card .c-notes{list-style:none;padding:0;margin:.4em 0;font-size:.9em}
.pjl-card .c-scroll{overflow-x:auto;max-width:100%}
.pjl-card .c-table{border-collapse:collapse;width:100%;font-size:.9em}
.pjl-card .c-table th,.pjl-card .c-table td{border:1px solid var(--bd);padding:4px 8px;text-align:left;vertical-align:top;overflow-wrap:break-word}
.pjl-card .c-table th{background:var(--card)}
.pjl-card .marks{display:flex;gap:6px;flex-wrap:wrap}
.pjl-card .mark{border:2px solid;border-radius:6px;padding:2px 10px;font-weight:700;cursor:help}
.pjl-card .good{color:var(--good)}.pjl-card .bad{color:var(--bad)}.pjl-card .unc{color:var(--unc)}.pjl-card .na{color:var(--mut)}
.pjl-card .q{list-style:none;padding:0;font-size:.9em}
.pjl-card .box{background:var(--card);border:1px solid var(--bd);border-radius:6px;padding:8px 12px;margin:6px 0;box-sizing:border-box}
.pjl-card .rv{white-space:pre-wrap;overflow-wrap:anywhere;overflow-x:auto;font:13px/1.4 ui-monospace,Menlo,Consolas,monospace}
.pjl-card .act{position:sticky;bottom:0;background:var(--bg);border-top:1px solid var(--bd);padding:10px 0;margin-top:20px}
.pjl-card .c-in{width:100%;box-sizing:border-box;padding:6px;margin-bottom:8px;font:inherit;background:var(--card);color:var(--fg);border:1px solid var(--bd);border-radius:4px}
.pjl-card .c-btn{font:inherit;font-weight:700;padding:8px 20px;margin-right:8px;border-radius:6px;border:2px solid;background:var(--bg);cursor:pointer}
@media(max-width:700px){.pjl-card .act .meta{display:none}.pjl-card .c-btn{padding:8px 12px;margin-right:6px}}
.pjl-card .c-btn{margin-bottom:6px}.pjl-card .c-acc,.pjl-card .c-accn{color:var(--good)}.pjl-card .c-rej{color:var(--bad)}.pjl-card .c-stp{color:var(--mut)}
.pjl-card .c-out{margin-top:8px;font-weight:600;overflow-wrap:anywhere}
.pjl-card .prop{border:2px solid var(--unc);border-radius:8px;padding:4px 14px 8px;margin:16px 0;box-sizing:border-box}
.pjl-card .c-hp{font-size:1.05rem;text-transform:none;letter-spacing:0;color:var(--fg);margin:.7em 0 .4em}
.pjl-card .c-h3{font-size:.95rem;margin:1em 0 .3em}.pjl-card .c-desc{margin:.3em 0}.pjl-card .ask{margin:.8em 0}
.pjl-card .c-diff{margin:0;border:1px solid var(--bd);border-radius:6px;overflow-x:auto;max-width:100%;background:var(--card);
font:12.5px/1.45 ui-monospace,Menlo,Consolas,monospace}
.pjl-card .dl{display:block;white-space:pre;overflow-wrap:normal;min-width:max-content;padding:0 8px}
.pjl-card .dl.a{background:var(--addbg);color:var(--fg)}.pjl-card .dl.d{background:var(--delbg);color:var(--fg)}
.pjl-card .dl.h{background:var(--hbg);color:var(--mut)}"""  # noqa: E501

JS = r"""(function(){var T=__ID__,me=document.currentScript,root=(me&&me.closest&&me.closest('.pjl-card'))||document.querySelector('.pjl-card');
if(!root)return;var q=function(s){return root.querySelector(s)},why=q('.c-why'),out=q('.c-out');
if(!why||!out)return;
function say(t){out.textContent=t}
function go(k){var r=why.value.trim().replace(/\s+/g,' '),t;
if(k=='yes')t='ACCEPT '+T+' | BASE yes';else if(k=='stop')t='STOP';
else{if(!r){say(k=='no'?'Write the reason first (what is wrong with this correction as a base).':'Write the reason first.');why.focus();return}
t=k=='no'?'ACCEPT '+T+' | BASE no: '+r:'REJECT '+T+': '+r}
function done(){say('Copied — paste this to the orchestrator: '+t)}
function fb(){say('Copy this: ');var f=document.createElement('input');f.type='text';f.readOnly=true;f.className='c-in';f.value=t;out.appendChild(f);f.focus();f.select()}
try{navigator.clipboard.writeText(t).then(done,fb)}catch(e){fb()}}
[['.c-acc','yes'],['.c-accn','no'],['.c-rej','rej'],['.c-stp','stop']].forEach(function(p){var b=q(p[0]);if(b)b.onclick=function(){go(p[1])}});})();"""  # noqa: E501


def main(case: Path | str, embed: str = "shadow") -> None:
    case = Path(case)
    if not case.is_dir():
        sys.exit(f"card.py: {case} is not a directory")
    cd, rd = sections(case / "case.md"), sections(case / "ruling.md")
    cid = (cd.get("id", "").strip().splitlines() or [case.name])[0].strip() or case.name
    ev = case / "evidence"
    angles = sorted((ev / "angles").glob("*.mp4")) if (ev / "angles").is_dir() else []
    old = [f for f in ("before.mp4", "after.mp4", "side_by_side.mp4") if (ev / f).is_file()]
    lead = (
        ["key.mp4"]
        if (ev / "key.mp4").is_file() or not old
        else (["side_by_side.mp4"] if old == ["side_by_side.mp4"] else ["before.mp4", "after.mp4"])
    )
    shown = set(lead) | {"angles/" + p.name for p in angles}
    bud = Budget(MAXTOTAL - 400_000)  # the rest of the page (text, CSS) is well under this
    names = {
        "key.mp4": "Key clip",
        "before.mp4": "Simulator as is",
        "after.mp4": "With demo correction",
        "side_by_side.mp4": "Simulator as is (left) vs. with demo correction (right)",
    }
    lead_html = "".join(video(case, "evidence/" + f, names[f], bud) for f in lead)  # clips first: they get the budget first
    expl, expl_notes = explanation(case, embed, bud)
    gal = "".join(video(case, f"evidence/angles/{p.name}", p.stem, bud) for p in angles)
    gal_html = f'<h2 class="c-h2">Camera angles</h2><div class="vids">{gal}</div>' if gal else ""
    items = evidence(cd, shown)
    ereason = evidence_html(case, items, bud) if cd.get("evidence") else f'<li class="c-li">{MISSING}</li>'
    chips, qlist = marks(rd)
    ov = one(rd, "overall")
    ovcls = "good" if ov.strip().lower() == "bug" else "bad" if "not" in ov.lower() else "na"
    extra = "".join(
        f'<div class="box"><b>{t}.</b> {block(rd, k)}</div>'
        for k, t in (("explanation_check", "Explanation check"), ("alternatives_tried", "Alternatives tried"))
        if k in rd
    )
    review = ""
    if (case / "review.md").is_file():
        txt = (case / "review.md").read_text(encoding="utf-8", errors="replace")
        review = (
            f'<details class="c-details"><summary>Judge\'s review of the explanation (it was sent back once)</summary>'
            f'<div class="box rv">{html.escape(txt)}</div></details>'
        )
    ide = html.escape(cid)
    flips = "".join(
        f'<p class="c-desc"><b>{who}:</b> {block(d, "flips")}</p>'
        for who, d in (("Correcting it (the Judge's own test)", rd), ("In the case", cd))
        if d.get("flips", "").strip()
    )
    body = f"""<div class="c-wrap">
<div class="meta">{ide} &middot; {one(cd, "simulator")} &middot; scene {one(cd, "scene")}<span class="chip">{one(cd, "kind")}</span></div>
<h1 class="c-h1">{one(cd, "claim")}</h1>
{flips}
<div class="vids{" one" if len(lead) == 1 else ""}">{lead_html}</div>
<p class="meta">As is = current version (pinned + accepted fixes)</p>
{demo_section(case, cd)}
{gal_html}
<h2 class="c-h2">Explanation</h2>{expl_notes}{expl}
<details class="c-details"><summary>+{len(items)} more evidence</summary><ul class="c-list">{ereason}</ul></details>
{parts(cd)}
<h2 class="c-h2">The bug</h2><p>{one(cd, "bug")} &mdash; <code class="c-code">{html.escape(one_raw(cd, "bug_location"))}</code></p>
<h2 class="c-h2">Alternative explanations</h2>{alternatives(cd)}
{sources(cd)}
<h2 class="c-h2">Judge</h2><div class="marks">{chips}</div><ul class="q">{qlist}</ul>
<p><b class="{ovcls}">Overall: {ov}</b> &mdash; {block(rd, "deciding_reason")}</p>{extra}{sources_check(rd)}{review}
<div class="box"><b>Open doubts.</b> {block(rd, "open_doubts")}</div>
<div class="box"><b>Strongest objection.</b> {block(cd, "strongest_objection")}</div>
<div class="act"><p class="meta">Replies: ACCEPT {ide} | BASE yes &middot; ACCEPT {ide} | BASE no: reason &middot; REJECT {ide}: reason &middot; STOP</p>
<input type="text" class="c-in c-why" placeholder="Reason (for BASE no or Reject)">
<button class="c-btn c-acc">Accept, base yes</button><button class="c-btn c-accn">Accept, base no</button><button class="c-btn c-rej">Reject</button><button class="c-btn c-stp">Stop</button><div class="c-out" role="status"></div></div>
</div>"""  # noqa: E501
    js = JS.replace("__ID__", json.dumps(cid).replace("</", "<\\/"))
    doc = (
        '<!doctype html><html lang="en"><head><meta charset="utf-8">'
        '<meta name="viewport" content="width=device-width,initial-scale=1">'
        f'<title>{ide}</title></head><body><div class="pjl-card"><style>{CSS}</style>{body}'
        f"<script>{js}</script></div></body></html>"
    )
    (case / "card.html").write_text(doc, encoding="utf-8")
    size = len(doc.encode())
    print(case / "card.html", f"{size / 1e6:.1f} MB", f"(embed: {embed})")
    if size >= HARD_LIMIT:
        sys.exit(f"card.py: the card is {size / 1e6:.1f} MB, over the 16 MB limit")


SEND_JS = r"""(function(){var T=__ID__,me=document.currentScript,root=(me&&me.closest&&me.closest('.pjl-card'))||document.querySelector('.pjl-card');
if(!root)return;var q=function(s){return root.querySelector(s)},why=q('.c-why'),out=q('.c-out');if(!why||!out)return;
function say(t){out.textContent=t}
function go(k){var r=why.value.trim().replace(/\s+/g,' '),t;if(k=='send')t='SEND '+T;else{if(!r){say('Write the reason first.');why.focus();return}t='HOLD '+T+': '+r}
function done(){say('Copied — paste this to the orchestrator: '+t)}
function fb(){say('Copy this: ');var f=document.createElement('input');f.type='text';f.readOnly=true;f.className='c-in';f.value=t;out.appendChild(f);f.focus();f.select()}
try{navigator.clipboard.writeText(t).then(done,fb)}catch(e){fb()}}
[['.c-acc','send'],['.c-rej','hold']].forEach(function(p){var b=q(p[0]);if(b)b.onclick=function(){go(p[1])}});})();"""  # noqa: E501


def fmarks(fr: dict[str, str]) -> tuple[str, str]:
    rows = {}
    for m in re.finditer(r"^\s*\|\s*(F[1-5])\s*\|\s*(yes|no)\s*\|([^|\n]*)", fr.get("answers", ""), re.M | re.I):
        rows[m.group(1).upper()] = (m.group(2).lower(), m.group(3).strip())
    names = {"F1": "general", "F2": "cost", "F3": "fundamental level", "F4": "correct", "F5": "balance"}
    chips, lis = [], []
    for q in ("F1", "F2", "F3", "F4", "F5"):
        ans, why = rows.get(q, ("", ""))
        cls = "na" if not ans else "good" if ans == "yes" else "bad"
        chips.append(
            f'<span class="mark {cls}" title="{html.escape(why, quote=True)}">'
            f"{q} {'✓' if ans == 'yes' else '✗' if ans else '–'}</span>"
        )
        lis.append(f'<li class="c-li {cls}"><b>{q} {names[q]}: {ans or "missing"}</b> {esc(why)}</li>')
    return "".join(chips), "".join(lis)


def runtime_limit_pct() -> float:
    """runtime_limit_pct of pjl/config.json (the card.py folder), default 5."""
    try:
        cfg = json.loads((Path(__file__).resolve().parent / "config.json").read_text(encoding="utf-8"))
        v = cfg.get("runtime_limit_pct", 5)
    except (OSError, ValueError, AttributeError):
        return 5
    return v if isinstance(v, (int, float)) and not isinstance(v, bool) else 5


def cost_section(fd: Path, fx: dict[str, str]) -> str:
    """The line cost.py measured (evidence/cost.md, its own file), then all of fix.md ## cost: the table, what stayed open
    and why a cost is needed.  Without ## cost, or when cost.md holds several different results, all of cost.md."""
    md = fd / "evidence" / "cost.md"
    text = md.read_text(encoding="utf-8", errors="replace").strip() if md.is_file() else ""
    written = fx.get("cost", "").strip()
    lines = [line.strip() for line in text.splitlines() if COST_LINE.search(line)]
    one_result = len({float(x) for line in lines for x in COST_LINE.findall(line)}) == 1
    whole = not written or (lines and not one_result)
    parts = [text if whole else "".join(lines[:1]), written]
    return "".join(f'<div class="box rv">{html.escape(p)}</div>' for p in parts if p) or f"<p>{MISSING}</p>"


def fix_card(fixdir: Path | str, embed: str = "shadow") -> None:
    fd = Path(fixdir)
    if not fd.is_dir():
        sys.exit(f"card.py: {fd} is not a directory")
    fid = fd.name
    cid = fid.rsplit("-F", 1)[0] + "-R" + fid.rsplit("-F", 1)[1] if "-F" in fid else fid
    case = fd.parent.parent / "cases" / cid
    cd, fx, fr = sections(case / "case.md"), sections(fd / "fix.md"), sections(fd / "fix_review.md")
    outcome = one_raw(fr, "outcome")
    bud = Budget(MAXTOTAL - 400_000)
    vid = video(fd, "evidence/key.mp4", "As is (left) | with the fix (right)", bud)
    expl, expl_notes = explanation(case, embed, bud) if case.is_dir() else ('<p class="miss">case directory missing</p>', "")
    chips, flist = fmarks(fr)
    remarks = f'<div class="box"><b>Remarks.</b> {block(fr, "remarks")}</div>' if fr.get("remarks", "").strip() else ""
    ide = html.escape(fid)
    patch = f'<h2 class="c-h2">The fix ({ide}/fix.diff)</h2>{diff_block(fd / "fix.diff", "fix.diff in the fix directory")}'
    if (fd / "send.diff").is_file():  # the fix is in a companion repository: the human is asked to send that patch
        patch = (
            f'<h2 class="c-h2">The fix that is sent ({ide}/send.diff)</h2>{diff_block(fd / "send.diff", "send.diff")}'
            f'<h2 class="c-h2">Its stand-in in the measurements (fix.diff, not sent)</h2><p>{block(fx, "stand_in")}</p>'
            '<details class="c-details"><summary>fix.diff</summary>'
            f"{diff_block(fd / 'fix.diff', 'fix.diff in the fix directory')}</details>"
        )
    warn = (
        ""
        if outcome == "approve"
        else (
            f'<div class="box bad"><b>The Reviewer has not approved this fix (outcome: '
            f"{html.escape(outcome)}). It must not be sent.</b></div>"
        )
    )
    limit = f"{runtime_limit_pct():g}"
    cost_html = cost_section(fd, fx)
    body = f"""<div class="c-wrap">
<div class="meta">{ide} &middot; case {html.escape(cid)} &middot; {one(cd, "simulator")}</div>
<h1 class="c-h1">{one(cd, "claim")}</h1>{warn}
<div class="vids one">{vid}</div>
<p class="meta">Made with the fix (not the demo correction): same scene, seed, camera and time window as the case.</p>
{patch}
<h2 class="c-h2">Level</h2><p>{block(fx, "level")}</p>
<h2 class="c-h2">Reviewer</h2><div class="marks">{chips}</div><ul class="q">{flist}</ul>{remarks}
<h2 class="c-h2">Cost (limit: at most {limit} % run time above the uncorrected simulator)</h2>{cost_html}
<h2 class="c-h2">Generality</h2><p>{block(fx, "generality")}</p>
<h2 class="c-h2">Pull request text</h2><div class="box rv">{html.escape(fx.get("pr_text", "missing"))}</div>
<h2 class="c-h2">Explanation (of the finding)</h2>{expl_notes}{expl}
<div class="act"><p class="meta">Replies: SEND {ide} &middot; HOLD {ide}: reason. When the reason says what to change, the fix is changed, reviewed and shown to you again. Only after SEND may the upstream PR be opened, by you or on your explicit instruction.</p>
<input type="text" class="c-in c-why" placeholder="Reason, or what to change (for HOLD)">
<button class="c-btn c-acc">Send upstream</button><button class="c-btn c-rej">Hold</button><div class="c-out" role="status"></div></div>
</div>"""  # noqa: E501
    js = SEND_JS.replace("__ID__", json.dumps(fid).replace("</", "<\\/"))
    doc = (
        '<!doctype html><html lang="en"><head><meta charset="utf-8">'
        '<meta name="viewport" content="width=device-width,initial-scale=1">'
        f'<title>{ide}</title></head><body><div class="pjl-card"><style>{CSS}</style>{body}'
        f"<script>{js}</script></div></body></html>"
    )
    (fd / "send_card.html").write_text(doc, encoding="utf-8")
    size = len(doc.encode())
    print(fd / "send_card.html", f"{size / 1e6:.1f} MB", f"(embed: {embed})")
    if size >= HARD_LIMIT:
        sys.exit(f"card.py: the card is {size / 1e6:.1f} MB, over the 16 MB limit")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(
        description=(__doc__ or "").split("\n\n")[0],
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=(__doc__ or "").split("\n\n", 1)[1],
    )
    ap.add_argument("case", nargs="?", help="case directory")
    ap.add_argument("--fix", metavar="FIXDIR", help="build the fix card (send_card.html) for the SEND/HOLD verification instead")
    ap.add_argument(
        "--embed",
        choices=("shadow", "scoped"),
        default="shadow",
        help="how the explanation is embedded (default shadow: declarative shadow DOM)",
    )
    args = ap.parse_args()
    if args.fix:
        fix_card(args.fix, args.embed)
    elif args.case:
        main(args.case, args.embed)
    else:
        ap.error("give a case directory, or --fix FIXDIR")
