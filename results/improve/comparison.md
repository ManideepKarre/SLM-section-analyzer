# Improvement round: before / after (qwen3-4b, CPU, no fine-tuning)

Quotes are the model's own quotes before repair (rule quotes excluded, they are exact by construction). Time = all model calls for one section on the 4-vCPU cloud container.

## Tuning set (16 sections, 4 seeded)

| Variant | Calls | Planted flaws found | Found as major | Quotes exact | Exact or format-only | Issues/review | Rule issues/review | Major/review | s/section (mean, median) |
|---|---|---|---|---|---|---|---|---|---|
| v3 original prompt (run 0) | 16 | 5/8 (62.5%) | 5/8 (62.5%) | 96.9% | 97.9% | 3.75 | 0 | 1.75 | 181.9, 161.3 |
| v4 prompt only (derived) | not run yet | | | | | | | | |
| v4 prompt + rules | not run yet | | | | | | | | |

## Held-out set (6 sections, 3 seeded, built after v4 was frozen)

| Variant | Calls | Planted flaws found | Found as major | Quotes exact | Exact or format-only | Issues/review | Rule issues/review | Major/review | s/section (mean, median) |
|---|---|---|---|---|---|---|---|---|---|
| v3 original prompt | not run yet | | | | | | | | |
| v4 prompt only (derived) | not run yet | | | | | | | | |
| v4 prompt + rules | not run yet | | | | | | | | |
| v4 + rules + two-step | not run yet | | | | | | | | |

Notes: planted-flaw matching uses bench/score.py (quote overlap with the planted sentence, or a keyword plus text overlap). Held-out counts are small (6 planted flaws per run; runs 0 and 1 are pooled where both exist).
