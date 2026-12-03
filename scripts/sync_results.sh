#!/usr/bin/env bash
# Every 30 minutes while the benchmark runs: re-score, rebuild the viewer, commit and push the results.
cd "$(dirname "$0")/.."
PY=${PY:-python}
while true; do
  $PY bench/score.py > /dev/null 2>&1
  $PY bench/make_viewer.py > /dev/null 2>&1
  git add results/ >/dev/null 2>&1
  if ! git diff --cached --quiet; then
    n=$(cat results/raw/*.jsonl 2>/dev/null | wc -l)
    git commit -q -m "Benchmark results update ($n calls scored)

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>
Claude-Session: https://claude.ai/code/session_01Mg4XSNxM9G2LkNxeQLM91L"
    for i in 1 2 3 4; do git push -q && break; sleep $((i*10)); done
  fi
  pgrep -f run_full_benchmark.sh > /dev/null || { echo "benchmark finished, last sync done"; break; }
  sleep 1800
done
