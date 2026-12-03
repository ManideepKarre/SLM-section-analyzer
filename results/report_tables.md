## Quality and reliability

| Model | Calls | Valid JSON % | Quotes exact % | Format-only % | Near-miss % | Fabricated % | Exact after repair % | Seeded flaws found % | ...as major % | Issues/review | Generic issues % |
|---|---|---|---|---|---|---|---|---|---|---|---|
| gemma3-4b | 32 | 100.0 | 84.8 | 4.3 | 1.7 | 9.1 | 89.1 | 75.0 (16) | 56.2 | 4.188 | 0.0 |
| gpt-4o-mini | 32 | 100.0 | 94.7 | 2.4 | 1.9 | 1.0 | 97.6 | 75.0 (16) | 68.8 | 3.469 | 0.0 |
| llama3.2-3b | 19 | 100.0 | 87.0 | 2.2 | 5.4 | 5.4 | 94.6 | 50.0 (8) | 25.0 | 3.789 | 0.0 |
| phi4-mini | 32 | 100.0 | 83.6 | 6.4 | 5.0 | 5.0 | 92.1 | 56.2 (16) | 37.5 | 2.219 | 0.0 |
| qwen3-1.7b | 16 | 100.0 | 76.9 | 6.4 | 10.3 | 6.4 | 92.3 | 25.0 (8) | 25.0 | 2.75 | 0.0 |
| qwen3-4b | 32 | 100.0 | 95.3 | 1.6 | 2.6 | 0.5 | 98.4 | 56.2 (16) | 56.2 | 3.688 | 0.0 |

## Consistency across repeated runs

| Model | Run pairs | Issue overlap F1 | Summary similarity | Avg diff in #issues |
|---|---|---|---|---|
| gemma3-4b | 16 | 0.435 | 0.748 | 0.375 |
| gpt-4o-mini | 16 | 0.449 | 0.774 | 0.438 |
| llama3.2-3b | 3 | 0.622 | 0.873 | 0.333 |
| phi4-mini | 16 | 0.373 | 0.547 | 0.312 |
| qwen3-1.7b | 0 | None | None | None |
| qwen3-4b | 16 | 0.684 | 0.697 | 0.375 |

## Agreement with baseline issues

| Model | Baseline issues recovered | Issues also in baseline | n |
|---|---|---|---|
| gemma3-4b | 0.32 | 0.271 | 32 |
| llama3.2-3b | 0.316 | 0.233 | 19 |
| phi4-mini | 0.263 | 0.354 | 32 |
| qwen3-1.7b | 0.182 | 0.177 | 16 |
| qwen3-4b | 0.341 | 0.282 | 32 |

## Speed and cost per section

| Model | Latency mean s | p50 | p90 | Input tok | Output tok | Output tok/s | Cost per section (USD) |
|---|---|---|---|---|---|---|---|
| gemma3-4b | 188.656 | 178.78 | 225.52 | 1592.594 | 793.75 | 4.246 | laptop_electricity_usd=0.000843, cpu_server_usd=0.007179, gpt4omini_equiv_usd=0.000715 |
| gpt-4o-mini | 7.638 | 6.98 | 8.25 | 1648.781 | 563.969 | 74.719 | api_usd=0.000586 |
| llama3.2-3b | 108.858 | 99.94 | 150.42 | 1509.316 | 577.474 | 5.369 | laptop_electricity_usd=0.000486, cpu_server_usd=0.004143, gpt4omini_equiv_usd=0.000573 |
| phi4-mini | 107.488 | 100.25 | 145.2 | 1474.75 | 449.531 | 4.25 | laptop_electricity_usd=0.000480, cpu_server_usd=0.004091, gpt4omini_equiv_usd=0.000491 |
| qwen3-1.7b | 86.294 | 83.53 | 99.66 | 1570.812 | 618.125 | 7.236 | laptop_electricity_usd=0.000385, cpu_server_usd=0.003284, gpt4omini_equiv_usd=0.000606 |
| qwen3-4b | 191.644 | 174.52 | 251.12 | 1571.531 | 848.844 | 4.512 | laptop_electricity_usd=0.000856, cpu_server_usd=0.007293, gpt4omini_equiv_usd=0.000745 |
