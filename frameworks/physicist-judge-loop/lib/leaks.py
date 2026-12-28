"""Remove credentials from what export.py and improve.py write for publication."""

from __future__ import annotations

import re

# kind -> pattern; the same table as SECRETS in the repository's tools/ss2r_registry.py, whose check refuses a match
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


def starts_word(m: re.Match[str]) -> bool:
    """The match does not continue a longer word.  (Tested here, not in the pattern: a pattern that starts with fixed text
    is found ten times faster.)"""
    return not re.match(r"[A-Za-z0-9_-]", m.string[max(m.start() - 1, 0) : m.start()])


def redact(text: str) -> tuple[str, list[str]]:
    """-> (the text with each credential replaced by <removed: kind>, the kinds found); the values are not returned."""
    found = []
    for kind, rx in SECRET_RE.items():

        def mark(m: re.Match[str], kind: str = kind) -> str:
            return f"<removed: {kind}>" if starts_word(m) else m.group(0)

        new = rx.sub(mark, text)
        found += [kind] * (new != text)
        text = new
    return text, found
