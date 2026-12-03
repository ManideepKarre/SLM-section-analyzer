## Quality and reliability

| Model | Calls | Valid JSON % | Quotes exact % | Near-miss % | Fabricated % | Exact after repair % | Seeded flaws found % | ...as major % | Issues/review | Generic issues % |
|---|---|---|---|---|---|---|---|---|---|---|
| qwen3-4b | 16 | 81.2 | 96.4 | 2.4 | 0.0 | 98.8 | 83.3 (6) | 83.3 | 4.231 | 0.0 |

## Consistency across repeated runs

| Model | Run pairs | Issue overlap F1 | Summary similarity | Avg diff in #issues |
|---|---|---|---|---|
| qwen3-4b | 0 | None | None | None |

## Speed and cost per section

| Model | Latency mean s | p50 | p90 | Input tok | Output tok | Output tok/s | Cost per section (USD) |
|---|---|---|---|---|---|---|---|
| qwen3-4b | 191.53 | 183.83 | 259.37 | 1557.75 | 925.5 | 4.941 | laptop_electricity_usd=0.000855, cpu_server_usd=0.007289, gpt4omini_equiv_usd=0.000789 |
