# Improvement round: before / after (qwen3-4b, CPU, no fine-tuning)

Quotes are the model's own quotes before repair (rule quotes excluded, they are exact by construction). Time = all model calls for one section on the 4-vCPU cloud container.

## Tuning set (16 sections, 4 seeded)

| Variant | Calls | Planted flaws found | Found as major | Quotes exact | Exact or format-only | Issues/review | Rule issues/review | Major/review | s/section (mean, median) |
|---|---|---|---|---|---|---|---|---|---|
| v3 original prompt (run 0) | 16 | 5/8 (62.5%) | 5/8 (62.5%) | 96.9% | 97.9% | 3.75 | 0 | 1.75 | 181.9, 161.3 |
| v4 prompt only (derived) | 16 | 6/8 (75.0%) | 6/8 (75.0%) | 95.0% | 96.0% | 4.06 | 0 | 2.56 | 197.9, 194.7 |
| v4 prompt + rules | 16 | 8/8 (100.0%) | 8/8 (100.0%) | 95.0% | 96.0% | 4.38 | 0.31 | 2.69 | 197.9, 194.7 |

## Held-out set (6 sections, 3 seeded, built after v4 was frozen)

| Variant | Calls | Planted flaws found | Found as major | Quotes exact | Exact or format-only | Issues/review | Rule issues/review | Major/review | s/section (mean, median) |
|---|---|---|---|---|---|---|---|---|---|
| v3 original prompt | 12 | 0/12 (0.0%) | 0/12 (0.0%) | 71.0% | 88.4% | 3.5 | 0 | 1.58 | 173.1, 169.1 |
| v4 prompt only (derived) | 12 | 2/12 (16.7%) | 2/12 (16.7%) | 74.7% | 86.7% | 4 | 0 | 2.5 | 193.9, 179.9 |
| v4 prompt + rules | 12 | 2/12 (16.7%) | 2/12 (16.7%) | 74.7% | 86.7% | 4.33 | 0.33 | 2.67 | 193.9, 179.9 |
| v4 + rules + two-step | 6 | 2/6 (33.3%) | 2/6 (33.3%) | 77.8% | 91.7% | 4.33 | 0.33 | 2.67 | 265.0, 278.1 |

Notes: planted-flaw matching uses bench/score.py (quote overlap with the planted sentence, or a keyword plus text overlap). Held-out counts are small (6 planted flaws per run; runs 0 and 1 are pooled where both exist).
