## Quality and reliability

| Model | Calls | Valid JSON % | Quotes exact % | Format-only % | Near-miss % | Fabricated % | Exact after repair % | Seeded flaws found % | ...as major % | Issues/review | Generic issues % |
|---|---|---|---|---|---|---|---|---|---|---|---|
| gemma3-4b | 16 | 100.0 | 81.4 | 5.1 | 0.8 | 12.7 | 87.3 | 75.0 (8) | 50.0 | 4.375 | 0.0 |
| gpt-4o-mini | 32 | 100.0 | 94.7 | 2.4 | 1.9 | 1.0 | 97.6 | 75.0 (16) | 68.8 | 3.469 | 0.0 |
| llama3.2-3b | 16 | 100.0 | 86.1 | 2.5 | 6.3 | 5.1 | 94.9 | 50.0 (8) | 25.0 | 3.875 | 0.0 |
| phi4-mini | 29 | 100.0 | 81.9 | 7.1 | 5.5 | 5.5 | 91.3 | 50.0 (10) | 30.0 | 2.207 | 0.0 |
| qwen3-1.7b | 16 | 100.0 | 76.9 | 6.4 | 10.3 | 6.4 | 92.3 | 25.0 (8) | 25.0 | 2.75 | 0.0 |
| qwen3-4b | 32 | 100.0 | 95.3 | 1.6 | 2.6 | 0.5 | 98.4 | 56.2 (16) | 56.2 | 3.688 | 0.0 |

## Consistency across repeated runs

| Model | Run pairs | Issue overlap F1 | Summary similarity | Avg diff in #issues |
|---|---|---|---|---|
| gemma3-4b | 0 | None | None | None |
| gpt-4o-mini | 16 | 0.449 | 0.774 | 0.438 |
| llama3.2-3b | 0 | None | None | None |
| phi4-mini | 13 | 0.346 | 0.54 | 0.231 |
| qwen3-1.7b | 0 | None | None | None |
| qwen3-4b | 16 | 0.684 | 0.697 | 0.375 |

## Agreement with baseline issues

| Model | Baseline issues recovered | Issues also in baseline | n |
|---|---|---|---|
| gemma3-4b | 0.286 | 0.236 | 16 |
| llama3.2-3b | 0.333 | 0.233 | 16 |
| phi4-mini | 0.244 | 0.345 | 29 |
| qwen3-1.7b | 0.182 | 0.177 | 16 |
| qwen3-4b | 0.341 | 0.282 | 32 |

## Speed and cost per section

| Model | Latency mean s | p50 | p90 | Input tok | Output tok | Output tok/s | Cost per section (USD) |
|---|---|---|---|---|---|---|---|
| gemma3-4b | 198.3 | 193.7 | 225.69 | 1593.188 | 816.188 | 4.13 | laptop_electricity_usd=0.000886, cpu_server_usd=0.007546, gpt4omini_equiv_usd=0.000729 |
| gpt-4o-mini | 7.638 | 6.98 | 8.25 | 1648.781 | 563.969 | 74.719 | api_usd=0.000586 |
| llama3.2-3b | 111.49 | 104.19 | 152.02 | 1549.875 | 581.25 | 5.265 | laptop_electricity_usd=0.000498, cpu_server_usd=0.004243, gpt4omini_equiv_usd=0.000581 |
| phi4-mini | 109.452 | 104.23 | 147.16 | 1512.31 | 455 | 4.225 | laptop_electricity_usd=0.000489, cpu_server_usd=0.004165, gpt4omini_equiv_usd=0.000500 |
| qwen3-1.7b | 86.294 | 83.53 | 99.66 | 1570.812 | 618.125 | 7.236 | laptop_electricity_usd=0.000385, cpu_server_usd=0.003284, gpt4omini_equiv_usd=0.000606 |
| qwen3-4b | 191.644 | 174.52 | 251.12 | 1571.531 | 848.844 | 4.512 | laptop_electricity_usd=0.000856, cpu_server_usd=0.007293, gpt4omini_equiv_usd=0.000745 |
