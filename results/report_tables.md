## Quality and reliability

| Model | Calls | Valid JSON % | Quotes exact % | Format-only % | Near-miss % | Fabricated % | Exact after repair % | Seeded flaws found % | ...as major % | Issues/review | Generic issues % |
|---|---|---|---|---|---|---|---|---|---|---|---|
| gemma3-4b | 6 | 100.0 | 93.5 | 0.0 | 0.0 | 2.2 | 93.5 | None (0) | None | 4.5 | 0.0 |
| phi4-mini | 16 | 100.0 | 94.3 | 0.0 | 0.0 | 4.3 | 94.3 | 62.5 (8) | 37.5 | 2.188 | 0.0 |
| qwen3-4b | 16 | 100.0 | 100.0 | 0.0 | 0.0 | 0.0 | 100.0 | 62.5 (8) | 62.5 | 3.75 | 0.0 |

## Consistency across repeated runs

| Model | Run pairs | Issue overlap F1 | Summary similarity | Avg diff in #issues |
|---|---|---|---|---|
| gemma3-4b | 0 | None | None | None |
| phi4-mini | 0 | None | None | None |
| qwen3-4b | 0 | None | None | None |

## Speed and cost per section

| Model | Latency mean s | p50 | p90 | Input tok | Output tok | Output tok/s | Cost per section (USD) |
|---|---|---|---|---|---|---|---|
| gemma3-4b | 223.008 | 196.9 | 292.71 | 1942 | 931.167 | 4.196 | laptop_electricity_usd=0.000996, cpu_server_usd=0.008487, gpt4omini_equiv_usd=0.000850 |
| phi4-mini | 112.495 | 109.68 | 151.19 | 1474.75 | 455.938 | 4.137 | laptop_electricity_usd=0.000502, cpu_server_usd=0.004281, gpt4omini_equiv_usd=0.000495 |
| qwen3-4b | 181.891 | 161.32 | 239.88 | 1571.625 | 850.312 | 4.744 | laptop_electricity_usd=0.000812, cpu_server_usd=0.006922, gpt4omini_equiv_usd=0.000746 |
