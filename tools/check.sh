#!/bin/bash
# What CI checks on code (.github/workflows/validate.yml), in one command, for a committed change.
#
#   tools/check.sh --fix     repair the style, and the lint that can be repaired; then check
#   tools/check.sh           check only: every check runs, the last lines say which failed
#
# Needs the tools of .github/requirements-ci.txt (python3 -m pip install -r it, best in a virtual environment) and npx.
cd "$(dirname "${BASH_SOURCE[0]}")/.." || exit 2
command -v ruff >/dev/null || {
  echo "check.sh: ruff not found; first: python3 -m pip install -r .github/requirements-ci.txt" >&2
  exit 2
}
biome="npx --yes @biomejs/biome@2.6.12"
scripts=$(git ls-files '*.sh' ':!contributions')
base=${BASE:-origin/main}
failed=()

run() { # NAME COMMAND...
  local name=$1 out
  shift
  if out=$("$@" 2>&1); then
    echo "ok      $name"
  else
    echo "FAILED  $name"
    tail -n 40 <<<"$out"
    failed+=("$name")
  fi
}

if [ "$1" = --fix ]; then
  ruff check --fix --quiet .
  ruff format --quiet .
  $biome check --write . >/dev/null 2>&1
  # shellcheck disable=SC2086  # a list of files without spaces
  shfmt -i 2 -ci -bn -w $scripts
fi
# shellcheck disable=SC2086  # lists of words on purpose
{
  run "Python style" ruff format --diff .
  run "Python lint" ruff check .
  run "types, Linux" mypy --platform linux
  run "types, macOS" mypy --platform darwin
  run "JavaScript and CSS" $biome ci --error-on-warnings .
  run "shell style" shfmt -i 2 -ci -bn -d $scripts
  run "shell lint" shellcheck $scripts
}
run "YAML style" yamllint --strict .github
run "workflows" actionlint
run "workflow security" zizmor --offline --no-progress .github
run "spelling" codespell
run "records" python3 tools/validate.py
coverage erase
run "unit tests" coverage run -m unittest discover -s tests
# a run that does nothing, but lists every file: one that no test touches then counts as 0 %, not as absent
coverage run --source=tools,agents,site,frameworks -m platform >/dev/null
coverage combine --quiet
coverage xml --quiet --fail-under=0
run "coverage, all code" coverage report
run "coverage, changed lines" diff-cover coverage.xml --compare-branch "$base" --fail-under 95
run "a test shows the change" python3 tools/check_tests.py --base "$base"
run "site" python3 site/build.py --no-cname --out "$(mktemp -d)"

[ ${#failed[@]} -eq 0 ] && echo "all checks passed" && exit 0
printf 'failed:'
printf ' [%s]' "${failed[@]}"
echo
exit 1
