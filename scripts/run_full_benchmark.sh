#!/usr/bin/env bash
# Full benchmark plan used for the report (about 6 hours on a 4-core CPU). Resumable: re-run to continue.
set -e
cd "$(dirname "$0")/.."
PY=${PY:-python}
# Pass 1: every SLM once over all 16 items (gives a complete first comparison early)
$PY bench/run_bench.py --models qwen3-4b phi4-mini gemma3-4b llama3.2-3b qwen3-1.7b --runs 1 --start-run 0
# Pass 2: second run of every SLM (consistency)
$PY bench/run_bench.py --models qwen3-4b phi4-mini gemma3-4b llama3.2-3b qwen3-1.7b --runs 1 --start-run 1
# Ablation: best candidate without constrained decoding (does the JSON grammar matter?)
$PY bench/run_bench.py --models qwen3-4b --runs 1 --no-constrained --tag unconstrained
# Third run of the main candidate, and the 7B upper bound once
$PY bench/run_bench.py --models qwen3-4b --runs 1 --start-run 2
$PY bench/run_bench.py --models qwen2.5-7b --runs 1 --start-run 0
