## Quality and reliability

| Model | Calls | Valid JSON % | Quotes exact % | Format-only % | Near-miss % | Fabricated % | Exact after repair % | Seeded flaws found % | ...as major % | Issues/review | Generic issues % |
|---|---|---|---|---|---|---|---|---|---|---|---|
| gemma3-4b | 32 | 100.0 | 84.8 | 4.3 | 1.7 | 9.1 | 89.1 | 75.0 (16) | 56.2 | 4.188 | 0.0 |
| gpt-4o-mini | 32 | 100.0 | 94.7 | 2.4 | 1.9 | 1.0 | 97.6 | 75.0 (16) | 68.8 | 3.469 | 0.0 |
| llama3.2-3b | 32 | 100.0 | 84.8 | 4.0 | 6.6 | 4.6 | 92.7 | 37.5 (16) | 18.8 | 3.656 | 0.0 |
| phi4-mini | 32 | 100.0 | 83.6 | 6.4 | 5.0 | 5.0 | 92.1 | 56.2 (16) | 37.5 | 2.219 | 0.0 |
| qwen3-1.7b | 32 | 100.0 | 78.1 | 6.5 | 8.4 | 7.1 | 89.0 | 31.2 (16) | 25.0 | 2.719 | 0.0 |
| qwen3-4b | 33 | 100.0 | 94.4 | 1.5 | 3.6 | 0.5 | 98.5 | 56.2 (16) | 56.2 | 3.667 | 0.0 |
| qwen3-4b__unconstrained | 16 | 100.0 | 97.9 | 2.1 | 0.0 | 0.0 | 97.9 | 62.5 (8) | 62.5 | 3.625 | 0.0 |

## Consistency across repeated runs

| Model | Run pairs | Issue overlap F1 | Summary similarity | Avg diff in #issues |
|---|---|---|---|---|
| gemma3-4b | 16 | 0.435 | 0.748 | 0.375 |
| gpt-4o-mini | 16 | 0.449 | 0.774 | 0.438 |
| llama3.2-3b | 16 | 0.349 | 0.67 | 0.812 |
| phi4-mini | 16 | 0.373 | 0.547 | 0.312 |
| qwen3-1.7b | 16 | 0.414 | 0.705 | 0.438 |
| qwen3-4b | 18 | 0.645 | 0.715 | 0.333 |
| qwen3-4b__unconstrained | 0 | None | None | None |

## Agreement with baseline issues

| Model | Baseline issues recovered | Issues also in baseline | n |
|---|---|---|---|
| gemma3-4b | 0.32 | 0.271 | 32 |
| llama3.2-3b | 0.234 | 0.182 | 32 |
| phi4-mini | 0.263 | 0.354 | 32 |
| qwen3-1.7b | 0.188 | 0.185 | 32 |
| qwen3-4b | 0.341 | 0.283 | 33 |
| qwen3-4b__unconstrained | 0.38 | 0.328 | 16 |

## Speed and cost per section

| Model | Latency mean s | p50 | p90 | Input tok | Output tok | Output tok/s | Cost per section (USD) |
|---|---|---|---|---|---|---|---|
| gemma3-4b | 188.656 | 178.78 | 225.52 | 1592.594 | 793.75 | 4.246 | laptop_electricity_usd=0.000843, cpu_server_usd=0.007179, gpt4omini_equiv_usd=0.000715 |
| gpt-4o-mini | 7.638 | 6.98 | 8.25 | 1648.781 | 563.969 | 74.719 | api_usd=0.000586 |
| llama3.2-3b | 107.776 | 99.26 | 148.83 | 1551.5 | 572 | 5.41 | laptop_electricity_usd=0.000481, cpu_server_usd=0.004101, gpt4omini_equiv_usd=0.000576 |
| phi4-mini | 107.488 | 100.25 | 145.2 | 1474.75 | 449.531 | 4.25 | laptop_electricity_usd=0.000480, cpu_server_usd=0.004091, gpt4omini_equiv_usd=0.000491 |
| qwen3-1.7b | 83.099 | 82.0 | 100.76 | 1571.406 | 617.812 | 7.528 | laptop_electricity_usd=0.000371, cpu_server_usd=0.003162, gpt4omini_equiv_usd=0.000606 |
| qwen3-4b | 192.278 | 176.92 | 250.69 | 1560.364 | 855.515 | 4.527 | laptop_electricity_usd=0.000859, cpu_server_usd=0.007317, gpt4omini_equiv_usd=0.000747 |
| qwen3-4b__unconstrained | 184.048 | 149.69 | 309.51 | 1875.875 | 1016.875 | 5.645 | laptop_electricity_usd=0.000822, cpu_server_usd=0.007004, gpt4omini_equiv_usd=0.000892 |
