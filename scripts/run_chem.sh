#!/usr/bin/env bash
# Chemistry/materials sections: qwen3-4b (2 runs, same settings as the main benchmark), then GPT-4o mini if a key
# is set in the environment (OPENAI_API_KEY). Waits for other runs so nothing shares the CPU.
set -e
cd "$(dirname "$0")/.."
PY=${PY:-python}
while pgrep -f "run_repeatability.sh|run_extra_tests.sh|run_improvement_round.sh" > /dev/null; do sleep 60; done
$PY bench/run_bench.py --models qwen3-4b --runs 2 --set data/benchmark/chem_v1.jsonl --outdir results/chem
if [ -n "$OPENAI_API_KEY" ]; then
  $PY bench/run_bench.py --models gpt-4o-mini --runs 2 --set data/benchmark/chem_v1.jsonl --outdir results/chem
else
  echo "OPENAI_API_KEY not set: skipping GPT-4o mini"
fi
$PY bench/score.py --raw results/chem --set data/benchmark/chem_v1.jsonl --out results/chem/summary.json
echo "chem done"
