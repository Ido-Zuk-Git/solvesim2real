#!/bin/bash
# mk_tree.sh DEST REV: a runnable robocasa tree (code of REV from pjl/fixes/runs/robocasa, or its working tree when REV is "worktree"; assets of the pinned export)
set -e
W=$PWD; D=$1; REV=$2; rm -rf "$D"; cp -Rc sim/.exports/robocasa-8471065f52d0 "$D"
if [ "$REV" = worktree ]; then git -C pjl/fixes/runs/robocasa diff 8471065f52d088a0070d310c0d6ed599d099089e > "$D.diff"
else git -C pjl/fixes/runs/robocasa diff 8471065f52d088a0070d310c0d6ed599d099089e "$REV" > "$D.diff"; fi
chmod -R u+w "$D/robocasa/models/fixtures" "$D/robocasa/environments" "$D/robocasa/models/assets/fixtures/cabinets" "$D/tests"
(cd "$D" && GIT_CEILING_DIRECTORIES="$W/$(dirname "$D")" git apply "$W/$D.diff")
for f in $(git -C pjl/fixes/runs/robocasa diff --name-only 8471065f52d088a0070d310c0d6ed599d099089e $([ "$REV" = worktree ] || echo "$REV")); do cmp "$D/$f" <([ "$REV" = worktree ] && cat pjl/fixes/runs/robocasa/$f || git -C pjl/fixes/runs/robocasa show "$REV:$f"); done; echo "$D ok"
