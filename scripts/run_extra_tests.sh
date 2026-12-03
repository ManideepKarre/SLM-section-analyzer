#!/usr/bin/env bash
# Long-section test and fallback test (real model). Waits for the improvement round so runs never share the CPU.
set -e
cd "$(dirname "$0")/.."
PY=${PY:-python}
while pgrep -f run_improvement_round.sh > /dev/null; do sleep 60; done
$PY bench/long_section_test.py
$PY bench/fallback_test.py
echo "extra tests done"
