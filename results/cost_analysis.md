# Cost analysis

Baseline cost per section: **$0.000586** (measured GPT-4o mini runs). An 80% cut means **<= $0.000117** per section.

| Model | Mean latency s | Laptop electricity $/1k sections | vs baseline | Rented 4-vCPU server $/1k | vs baseline |
|---|---|---|---|---|---|
| gpt-4o-mini (API) | 7.638 | $0.586 (API) | 0% | - | - |
| qwen3-1.7b | 83.099 | $0.371 | +37% | $3.16 | -440% |
| phi4-mini | 107.488 | $0.480 | +18% | $4.09 | -598% |
| llama3.2-3b | 107.776 | $0.481 | +18% | $4.10 | -600% |
| qwen2.5-7b | 130.984 | $0.585 | +0% | $4.98 | -751% |
| qwen3-4b__unconstrained | 184.048 | $0.822 | -40% | $7.00 | -1095% |
| gemma3-4b | 188.656 | $0.843 | -44% | $7.18 | -1125% |
| qwen3-4b | 191.135 | $0.854 | -46% | $7.27 | -1141% |

Positive % = cheaper than the baseline; negative % = more expensive.

## What it would take to reach an 80% cut

- Laptop you already own (35 W extra, EUR 0.396/kWh): a review must take **<= 26 s** of full-load CPU time.
- Rented server at $0.137/h, fully utilised: a review must take **<= 3.1 s**.

Assumptions: laptop extra power draw (35 W) is an estimate, not measured; the server scenario assumes 100% utilisation (any idle time raises cost); hardware purchase, maintenance and engineering time are excluded; API prices are list prices without batch discounts (OpenAI's Batch API halves the baseline cost, which makes the target harder).
