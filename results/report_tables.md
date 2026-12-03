## Quality and reliability

| Model | Calls | Valid JSON % | Quotes exact % | Format-only % | Near-miss % | Fabricated % | Exact after repair % | Seeded flaws found % | ...as major % | Issues/review | Generic issues % |
|---|---|---|---|---|---|---|---|---|---|---|---|
| gemma3-4b | 16 | 100.0 | 81.4 | 5.1 | 0.8 | 12.7 | 87.3 | 75.0 (8) | 50.0 | 4.375 | 0.0 |
| gpt-4o-mini | 32 | 100.0 | 94.7 | 2.4 | 1.9 | 1.0 | 97.6 | 75.0 (16) | 68.8 | 3.469 | 0.0 |
| llama3.2-3b | 16 | 100.0 | 86.1 | 2.5 | 6.3 | 5.1 | 94.9 | 50.0 (8) | 25.0 | 3.875 | 0.0 |
| phi4-mini | 16 | 100.0 | 84.3 | 8.6 | 4.3 | 2.9 | 95.7 | 62.5 (8) | 37.5 | 2.188 | 0.0 |
| qwen3-1.7b | 7 | 100.0 | 74.3 | 5.7 | 11.4 | 8.6 | 91.4 | None (0) | None | 2.714 | 0.0 |
| qwen3-4b | 16 | 100.0 | 96.9 | 1.0 | 2.1 | 0.0 | 100.0 | 62.5 (8) | 62.5 | 3.75 | 0.0 |

## Consistency across repeated runs

| Model | Run pairs | Issue overlap F1 | Summary similarity | Avg diff in #issues |
|---|---|---|---|---|
| gemma3-4b | 0 | None | None | None |
| gpt-4o-mini | 16 | 0.449 | 0.774 | 0.438 |
| llama3.2-3b | 0 | None | None | None |
| phi4-mini | 0 | None | None | None |
| qwen3-1.7b | 0 | None | None | None |
| qwen3-4b | 0 | None | None | None |

## Agreement with baseline issues

| Model | Baseline issues recovered | Issues also in baseline | n |
|---|---|---|---|
| gemma3-4b | 0.286 | 0.236 | 16 |
| llama3.2-3b | 0.333 | 0.233 | 16 |
| phi4-mini | 0.318 | 0.479 | 16 |
| qwen3-1.7b | 0.143 | 0.167 | 7 |
| qwen3-4b | 0.344 | 0.271 | 16 |

## Speed and cost per section

| Model | Latency mean s | p50 | p90 | Input tok | Output tok | Output tok/s | Cost per section (USD) |
|---|---|---|---|---|---|---|---|
| gemma3-4b | 198.3 | 193.7 | 225.69 | 1593.188 | 816.188 | 4.13 | laptop_electricity_usd=0.000886, cpu_server_usd=0.007546, gpt4omini_equiv_usd=0.000729 |
| gpt-4o-mini | 7.638 | 6.98 | 8.25 | 1648.781 | 563.969 | 74.719 | api_usd=0.000586 |
| llama3.2-3b | 111.49 | 104.19 | 152.02 | 1549.875 | 581.25 | 5.265 | laptop_electricity_usd=0.000498, cpu_server_usd=0.004243, gpt4omini_equiv_usd=0.000581 |
| phi4-mini | 112.495 | 109.68 | 151.19 | 1474.75 | 455.938 | 4.137 | laptop_electricity_usd=0.000502, cpu_server_usd=0.004281, gpt4omini_equiv_usd=0.000495 |
| qwen3-1.7b | 95.38 | 90.04 | 119.56 | 1905.286 | 669.571 | 7.057 | laptop_electricity_usd=0.000426, cpu_server_usd=0.003630, gpt4omini_equiv_usd=0.000688 |
| qwen3-4b | 181.891 | 161.32 | 239.88 | 1571.625 | 850.312 | 4.744 | laptop_electricity_usd=0.000812, cpu_server_usd=0.006922, gpt4omini_equiv_usd=0.000746 |
