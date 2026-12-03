# Fallback test

Section: `2612.01930__discussion-and-limitations`. Primary model fails on purpose; fallback = real qwen3-4b.

| Forced failure | Attempt trail (backend: parse status) | Fallback used | Final review valid | Final quotes exact | Time s |
|---|---|---|---|---|---|
| invalid output (prose, no JSON) | broken-prose: invalid → broken-prose: invalid → Qwen3-4B-Instruct-2507-Q4_K_M: ok | True | True | 5/5 | 87.78 |
| output cut off at the token limit | broken-truncated: invalid (cut off) → broken-truncated: invalid (cut off) → Qwen3-4B-Instruct-2507-Q4_K_M: ok | True | True | 5/5 | 107.01 |
| valid JSON, wrong schema | broken-bad_schema: invalid → Qwen3-4B-Instruct-2507-Q4_K_M: ok | True | True | 5/5 | 110.84 |
| made-up quotes (quote accuracy below 60%) | broken-fake_quotes: ok → Qwen3-4B-Instruct-2507-Q4_K_M: ok | True | True | 5/5 | 101.79 |

## How often fallbacks were needed in the real benchmark

| Raw file | Calls | Truncation retries | Grammar retries (fallback 1) | Escalations (fallback 2) | Failed after all fallbacks | Chunked sections |
|---|---|---|---|---|---|---|
| results/raw/gemma3-4b.jsonl | 32 | 0 | 0 | 0 | 0 | 2 |
| results/raw/gpt-4o-mini.jsonl | 32 | 0 | 0 | 0 | 0 | 2 |
| results/raw/llama3.2-3b.jsonl | 32 | 0 | 0 | 0 | 0 | 2 |
| results/raw/phi4-mini.jsonl | 32 | 0 | 0 | 0 | 0 | 0 |
| results/raw/qwen2.5-7b.jsonl | 16 | 0 | 0 | 0 | 0 | 1 |
| results/raw/qwen3-1.7b.jsonl | 32 | 0 | 0 | 0 | 0 | 2 |
| results/raw/qwen3-4b.jsonl | 48 | 0 | 0 | 0 | 0 | 3 |
| results/raw/qwen3-4b__unconstrained.jsonl | 16 | 0 | 4 | 0 | 0 | 1 |
| results/improve/heldout/qwen3-4b__v3.jsonl | 12 | 0 | 0 | 0 | 0 | 0 |
| results/improve/heldout/qwen3-4b__v4rules.jsonl | 12 | 0 | 0 | 0 | 0 | 0 |
| results/improve/heldout/qwen3-4b__v4rules2step.jsonl | 6 | 0 | 0 | 0 | 0 | 0 |
| results/improve/tuning/qwen3-4b__v4rules.jsonl | 16 | 0 | 0 | 0 | 0 | 1 |

Fallback 1 = retry the same model with grammar-constrained decoding. Fallback 2 = escalate the section to another backend (not enabled in the benchmark runs, so it is 0 by design). With the grammar on, the only remaining way to get invalid output is a cut-off answer, which has its own retry.
