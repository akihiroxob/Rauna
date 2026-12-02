#!/usr/bin/env bash
# Reproduce archived scenarios into a fresh directory.
set -euo pipefail
here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
out="${1:-$here/reproduced-$(date +%Y%m%d-%H%M%S)}"
if [[ -e "$out" ]]; then
  echo "Refusing to overwrite: $out" >&2
  exit 1
fi
mkdir -p "$out"
out="$(cd "$out" && pwd)"
"${CXX:-g++}" -O3 -std=c++17 "$here/src/twomoons.cpp" -o "$out/twomoons"
"${CXX:-g++}" -O3 -std=c++17 "$here/src/twomoons-spin.cpp" -o "$out/twomoons-spin"
run() {
  local binary="$1" label="$2"
  shift 2
  echo "Running $label..."
  "$out/$binary" "$@" > "$out/$label.txt"
  if grep -q '^FAIL' "$out/$label.txt" || ! grep -q '^TOTAL ' "$out/$label.txt"; then
    echo "Simulation failed; consult $out/$label.txt" >&2
    exit 1
  fi
}
run twomoons base10k     10000 2   90  0 0 0
run twomoons fine10k     10000 1   90  0 0 0
run twomoons finer10k    10000 0.5 90  0 0 0
run twomoons phase10k    10000 2   0   0 0 0
run twomoons opposite10k 10000 1   180 0 0 0
run twomoons tilt10k     10000 2   90  5 .02 .03
run twomoons base100k    100000 2  90  0 0 0
run twomoons-spin spin10k      10000 2 90 0 0 0
run twomoons-spin spintilt10k  10000 2 90 5 .02 .03
run twomoons-spin spinearth10k 10000 2 90 0 0 0 1
python3 "$here/summarize.py" "$out"
echo "Output: $out"
