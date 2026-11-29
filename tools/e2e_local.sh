#!/bin/sh
# Loop ONE browser test on the Mac as a GitHub runner plays it (#275): the land drawn on the CPU, the page's CPU slowed
# (tests/e2e/conftest.py RUNNER_LIKE), frames ~100-120 ms as in the CI logs. To turn a flake red in minutes, not a CI hour
# a try. Never the whole suite (GitHub runs that): one test id, up to n times (10 if not said), stopping at its first red.
#   tools/e2e_local.sh 'tests/e2e/test_e2e_leap_terrain.py::test_a_jump_that_comes_down_against_a_step_goes_on_up_it[True]' 20
# Two loops on the Mac at most (CLAUDE.md: keep it usable): two lock slots, and none taken while the load is 8 or more; at nice 10.
# E2E_RUNNER_LIKE: the page's CPU slowdown (20), on the efficiency cores (taskpolicy -c background): frames ~100 ms, as the
# runners' 117, and the land made as a runner makes it. (30x on the fast cores drew frames as slow, but made the land so slowly
# that it was not at rest after 20 s, 1536 tiles to draw: never in 126 CI job logs. A runner is slow in its drawing, not 30x in
# its JS.) PYTHON: the interpreter (the worktree's .venv).
set -u
[ $# -ge 1 ] || { echo "usage: $0 <test id> [n]" >&2; exit 2; }
id=$1 n=${2:-10}
# (never the whole suite: an empty id gave pytest no test to pick, and `-m e2e` ran all of them on the Mac, 5 h 33 at load 9 to 14, #353.
#  ONE test: a file's test, `path::name`; a file or a folder alone is many. n: 1 to 10)
case $id in tests/e2e/*.py::?*) ;; *) echo "$0: one test id, tests/e2e/<file>.py::<test>, not '$id' (never a file, a folder or the whole suite: GitHub runs those)" >&2; exit 2 ;; esac
case $id in *[[:space:]]tests/*) echo "$0: one test id, not several: '$id'" >&2; exit 2 ;; esac
case $n in ''|*[!0-9]*) echo "$0: n is a number, 1 to 10, not '$n'" >&2; exit 2 ;; esac
[ "$n" -ge 1 ] && [ "$n" -le 10 ] || { echo "$0: n is 1 to 10, not $n" >&2; exit 2; }
cd "$(dirname "$0")/.." || exit 2
py=${PYTHON:-.venv/bin/python}
load() { sysctl -n vm.loadavg | awk '{print int($2)}'; }
lock=
while [ -z "$lock" ]; do
  for s in 1 2; do
    l=/tmp/nexel-e2e-local.$s.lock
    [ -d "$l" ] && ! kill -0 "$(cat "$l/pid" 2>/dev/null)" 2>/dev/null && rm -rf "$l"   # (its loop gone)
    if [ "$(load)" -lt 8 ] && mkdir "$l" 2>/dev/null; then lock=$l; break; fi
  done
  [ -n "$lock" ] || { echo "waiting: load $(load), loops: $(cat /tmp/nexel-e2e-local.*.lock/what 2>/dev/null | tr '\n' ' ')"; sleep 30; }
done
echo $$ > "$lock/pid"; echo "$id" > "$lock/what"
tree() { for c in $(pgrep -P "$1"); do tree "$c"; kill "$c" 2>/dev/null; done; }   # (the test's server and Chrome too: shut, not left running)
trap 'tree $$; rm -rf "$lock"' EXIT
trap 'exit 130' INT TERM
ecores=$(command -v taskpolicy >/dev/null && echo "taskpolicy -c background")   # (macOS: the efficiency cores)
out=$(mktemp -d)
red=0
for k in $(seq 1 "$n"); do
  E2E_RUNNER_LIKE=${E2E_RUNNER_LIKE:-20} nice -n 10 $ecores "$py" -m pytest -m e2e -n 0 -p no:randomly -p no:cacheprovider -q --timeout=300 "$id" > "$out/$k.txt" 2>&1
  r=$?
  frame=$(grep -o 'a frame of the game: [0-9]* ms' "$out/$k.txt" | grep -o '[0-9]*')
  if [ $r -eq 0 ]; then echo "run $k: pass (frame ${frame:-?} ms)"; else red=$((red + 1)); echo "run $k: FAIL (frame ${frame:-?} ms): $out/$k.txt"; grep -m1 -E '^E ' "$out/$k.txt" | cut -c1-300; break; fi
done
echo "$red red in $k runs ($id); logs in $out"
[ $red -eq 0 ]
