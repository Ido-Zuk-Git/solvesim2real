"""Where a new branch of the user's SolveSim2Real checkout starts: a pull request with results holds one run."""

from __future__ import annotations

import subprocess
from pathlib import Path


def main_ref(repo: Path) -> str | None:
    """The repository's main branch as this checkout knows it: upstream/main, else origin/main, else main."""
    for ref in ("upstream/main", "origin/main", "main"):
        full = f"refs/heads/{ref}" if ref == "main" else f"refs/remotes/{ref}"
        if (
            subprocess.run(["git", "-C", str(repo), "rev-parse", "--verify", "--quiet", full], capture_output=True).returncode
            == 0
        ):
            return ref
    return None
