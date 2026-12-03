#!/usr/bin/env bash
# Improvement round for qwen3-4b: current prompt (v3) vs improved (v4 = checklists + severity rules + rule net).
# Tuning set results for v3 already exist in results/raw/qwen3-4b.jsonl (runs 0-2).
set -e
cd "$(dirname "$0")/.."
PY=${PY:-python}
while pgrep -f run_full_benchmark.sh > /dev/null; do sleep 60; done   # never share the CPU with another run
T=results/improve/tuning; H=results/improve/heldout; HS=data/benchmark/heldout_v1.jsonl
# A. improved version on the tuning set
$PY bench/run_bench.py --models qwen3-4b --runs 1 --prompt v4 --rules --tag v4rules --outdir $T
# B. held-out set: before and after
$PY bench/run_bench.py --models qwen3-4b --runs 1 --set $HS --tag v3 --outdir $H
$PY bench/run_bench.py --models qwen3-4b --runs 1 --set $HS --prompt v4 --rules --tag v4rules --outdir $H
# C. second runs on held-out (consistency + more samples), then optional two-step on held-out
$PY bench/run_bench.py --models qwen3-4b --runs 1 --start-run 1 --set $HS --tag v3 --outdir $H
$PY bench/run_bench.py --models qwen3-4b --runs 1 --start-run 1 --set $HS --prompt v4 --rules --tag v4rules --outdir $H
$PY bench/run_bench.py --models qwen3-4b --runs 1 --set $HS --prompt v4 --rules --two-step --tag v4rules2step --outdir $H
echo "improvement round done"
