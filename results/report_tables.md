## Quality and reliability

| Model | Calls | Valid JSON % | Quotes exact % | Format-only % | Near-miss % | Fabricated % | Exact after repair % | Seeded flaws found % | ...as major % | Issues/review | Generic issues % |
|---|---|---|---|---|---|---|---|---|---|---|---|
| gemma3-4b | 16 | 100.0 | 77.1 | 5.1 | 1.7 | 12.7 | 83.9 | 75.0 (8) | 50.0 | 4.375 | 0.0 |
| llama3.2-3b | 5 | 100.0 | 84.6 | 3.8 | 7.7 | 3.8 | 96.2 | None (0) | None | 4 | 0.0 |
| phi4-mini | 16 | 100.0 | 72.9 | 7.1 | 14.3 | 4.3 | 94.3 | 62.5 (8) | 37.5 | 2.188 | 0.0 |
| qwen3-4b | 16 | 100.0 | 95.9 | 1.0 | 3.1 | 0.0 | 100.0 | 62.5 (8) | 62.5 | 3.75 | 0.0 |

## Consistency across repeated runs

| Model | Run pairs | Issue overlap F1 | Summary similarity | Avg diff in #issues |
|---|---|---|---|---|
| gemma3-4b | 0 | None | None | None |
| llama3.2-3b | 0 | None | None | None |
| phi4-mini | 0 | None | None | None |
| qwen3-4b | 0 | None | None | None |

## Speed and cost per section

| Model | Latency mean s | p50 | p90 | Input tok | Output tok | Output tok/s | Cost per section (USD) |
|---|---|---|---|---|---|---|---|
| gemma3-4b | 198.3 | 193.7 | 225.69 | 1593.188 | 816.188 | 4.13 | laptop_electricity_usd=0.000886, cpu_server_usd=0.007546, gpt4omini_equiv_usd=0.000729 |
| llama3.2-3b | 128.806 | 108.45 | 188.23 | 1951.8 | 638.6 | 5.123 | laptop_electricity_usd=0.000575, cpu_server_usd=0.004902, gpt4omini_equiv_usd=0.000676 |
| phi4-mini | 112.495 | 109.68 | 151.19 | 1474.75 | 455.938 | 4.137 | laptop_electricity_usd=0.000502, cpu_server_usd=0.004281, gpt4omini_equiv_usd=0.000495 |
| qwen3-4b | 181.891 | 161.32 | 239.88 | 1571.625 | 850.312 | 4.744 | laptop_electricity_usd=0.000812, cpu_server_usd=0.006922, gpt4omini_equiv_usd=0.000746 |
