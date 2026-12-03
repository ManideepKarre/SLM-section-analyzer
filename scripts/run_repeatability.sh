#!/usr/bin/env bash
# 25x repeatability test. Waits for the other queued runs so nothing shares the CPU.
set -e
cd "$(dirname "$0")/.."
PY=${PY:-python}
while pgrep -f "run_improvement_round.sh|run_extra_tests.sh" > /dev/null; do sleep 60; done
$PY bench/repeatability_test.py
echo "repeatability done"
