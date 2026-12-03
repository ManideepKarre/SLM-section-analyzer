# Model selection

The brief asks for a small open model that runs on a CPU (no GPU), ideally offline, and is energy-efficient.
That gives five hard requirements and two soft ones:

| Requirement | Why it matters here | How it was checked |
|---|---|---|
| Size ≤ ~8B parameters, ≤ ~5 GB at 4-bit | Must fit in laptop RAM next to other apps; generation speed on CPU scales roughly with model size | GGUF file size at Q4_K_M |
| Open weights with a licence that allows commercial use | Scivalon would deploy it in a product | Licence on the model card |
| Usable speed on CPU | Every second of CPU time costs electricity or server hours (see `results/cost_analysis.md`) | Measured on the 4-vCPU benchmark machine |
| Context ≥ 8K tokens | A paper section plus the prompt is 1.5K–7K tokens; longer sections are chunked at 3K | Model card |
| Reliable JSON output | The service must always return the schema | Measured: valid JSON % (all models reach 100% with grammar-constrained decoding, see below) |
| Instruction following (soft) | Quotes must be copied word for word; points must be specific | Measured: exact-quote %, planted-flaw recall, blind judge |
| Model diversity (soft) | Different families fail differently, so one family's weakness isn't mistaken for "SLMs can't do this" | Four vendors: Alibaba, Microsoft, Google, Meta |

All models run as Q4_K_M GGUF files through llama.cpp (llama-cpp-python), or through Ollama on Windows/macOS.
Q4_K_M is the usual quality/size sweet spot: about 4.8 bits per weight, with a small quality loss against 8-bit
and a big speed and memory gain on CPU.

## The six models tested

Measured numbers are from the benchmark (16 sections, 2 runs each unless noted, 4-vCPU cloud CPU, grammar on).

| Model | Params | Q4 file | Licence | Context | Gen. speed (tok/s) | Mean s/section | Exact quotes | Planted flaws found | Judge mean (1–5) | Why it was included |
|---|---|---|---|---|---|---|---|---|---|---|
| **Qwen3-4B-Instruct-2507** (default) | 4.0B | 2.5 GB | Apache 2.0 | 256K | 4.5 | 191 | **94.7%** | 62.5% | **4.31** | Best-known 4B instruction model in 2026; strong JSON and long context |
| Phi-4-mini-instruct | 3.8B | 2.5 GB | MIT | 128K | 4.3 | 107 | 83.6% | 56.2% | 3.58 | Trained on reasoning/academic-style data; most permissive licence |
| Gemma 3 4B it | 4.0B | 2.5 GB | Gemma Terms of Use | 128K | 4.2 | 189 | 84.8% | **75.0%** | 4.17 | Different family (Google) for diversity |
| Llama 3.2 3B Instruct | 3.2B | 2.0 GB | Llama 3.2 Community Licence | 128K | 5.4 | 108 | 84.8% | 37.5% | 3.05 | The most widely used small baseline |
| Qwen3-1.7B | 1.7B | 1.1 GB | Apache 2.0 | 32K | 7.5 | 83 | 78.1% | 31.2% | 2.77 | Low-cost end: how small can we go? Also the only option for a ~2 GB-free laptop |
| Qwen2.5-7B-Instruct (1 run) | 7.6B | 4.7 GB | Apache 2.0 | 128K | 3.1 | 131 | 88.1% | 50.0% | not judged | Upper bound of what fits on a 16 GB laptop |

For comparison, GPT-4o mini: 94.7% exact quotes, 75% planted flaws, judge mean 3.84, 7.6 s per section.

**Choice: Qwen3-4B-Instruct-2507** is the default. It has the best quote accuracy (tied with GPT-4o mini), the
best run-to-run consistency (issue overlap F1 0.62 vs 0.45 for GPT-4o mini) and the best judge mean. Its
weaknesses: it is the slowest of the 4B models because it writes the longest reviews (≈850 output tokens), it
raises more invalid issues than GPT-4o mini (0.69 vs 0.25 per review), and Gemma 3 finds more planted flaws.

Notes on reading the table:
- Speed is dominated by output length, not size alone. Qwen2.5-7B generates slowest (3.1 tok/s) but writes short
  reviews, so its time per section is lower than Qwen3-4B's.
- Planted-flaw recall uses only 4 seeded sections × 2 flaws, so one flaw = 12.5 points. Treat differences under
  ~25 points as noise.
- Valid JSON is 100% for every model because of grammar-constrained decoding (`slm_analyzer/schema.py`,
  `REVIEW_GBNF`). Without the grammar, Qwen3-4B needed a grammar retry on 4 of 16 sections (ablation run
  `results/raw/qwen3-4b__unconstrained.jsonl`).

## Models considered and rejected

| Model | Reason for rejecting |
|---|---|
| Qwen3-8B, Llama 3.1 8B, Mistral 7B and other 7–9B models | Too slow without a GPU: expected ~2–3 tok/s on 4 vCPUs, so 4–6 min per section, already 3× over the cost target. Qwen2.5-7B was tested as the one representative of this size, and it confirmed the problem. ~5 GB files also don't fit the demo laptop. |
| Qwen3-4B "thinking" variant, DeepSeek-R1 distills | They write a hidden reasoning trace before answering, often 1,000+ tokens. On CPU that multiplies the time and cost per section. The instruct (non-thinking) 2507 release was picked for that reason. |
| Gemma 3 1B, Qwen3-0.6B, SmolLM2 (≤1B) | Too weak for a reviewing task. Qwen3-1.7B already drops to 78% exact quotes and 31% planted-flaw recall, so smaller models were not worth the run time. |
| Phi-3.5-mini | Superseded by Phi-4-mini (same size, newer training). |
| Llama 3.2 1B | Same reasoning as the ≤1B group; Llama 3.2 3B already scores lowest of the 3–4B models. |
| 8-bit or full-precision versions of the chosen models | About 2× the memory and slower on CPU; Q4_K_M quality was already good enough to match GPT-4o mini on quotes. |
| Fine-tuned variants | Out of scope for this round (no GPU). See "next steps" in REPORT.md. |

## Hardware note for the demo laptop

The demo laptop has only ~2 GB of free disk. Qwen3-4B (2.5 GB through Ollama) needs about 3 GB free including
temporary files, so either free ~1.5 GB or use **Qwen3-1.7B (`qwen3:1.7b`, about 1.4 GB)** as the demo model.
Be honest in the demo that 1.7B is noticeably weaker (see the table above). README → "Demo" has the steps.
