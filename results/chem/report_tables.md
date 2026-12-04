## Quality and reliability

| Model | Calls | Valid JSON % | Quotes exact % | Format-only % | Near-miss % | Fabricated % | Exact after repair % | Seeded flaws found % | ...as major % | Issues/review | Generic issues % |
|---|---|---|---|---|---|---|---|---|---|---|---|
| gpt-4o-mini | 6 | 100.0 | 92.7 | 0.0 | 7.3 | 0.0 | 100.0 | None (0) | None | 3.833 | 0.0 |
| qwen3-4b | 6 | 100.0 | 71.8 | 7.7 | 12.8 | 7.7 | 84.6 | None (0) | None | 3.833 | 0.0 |

## Consistency across repeated runs

| Model | Run pairs | Issue overlap F1 | Summary similarity | Avg diff in #issues |
|---|---|---|---|---|
| gpt-4o-mini | 3 | 0.172 | 0.708 | 0.333 |
| qwen3-4b | 3 | 0.536 | 0.724 | 0.333 |

## Agreement with baseline issues

| Model | Baseline issues recovered | Issues also in baseline | n |
|---|---|---|---|
| qwen3-4b | 0.111 | 0.097 | 6 |

## Speed and cost per section

| Model | Latency mean s | p50 | p90 | Input tok | Output tok | Output tok/s | Cost per section (USD) |
|---|---|---|---|---|---|---|---|
| gpt-4o-mini | 9.81 | 7.9 | 14.51 | 2667.5 | 678.833 | 68.969 | api_usd=0.000807 |
| qwen3-4b | 202.882 | 204.4 | 250.95 | 2422.333 | 928.5 | 4.718 | laptop_electricity_usd=0.000906, cpu_server_usd=0.007721, gpt4omini_equiv_usd=0.000920 |

(The blind judge was not run on the chemistry sections.)
