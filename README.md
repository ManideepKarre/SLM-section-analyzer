# SLM Research-Paper Section Analyzer

A standalone service that reviews **one section of a research paper** with a **small open language model running
on a CPU** (no GPU, works offline). It returns structured JSON: a summary, strengths, issues with severity and a
suggested fix, exact supporting quotes, and overall improvements. Every quote is checked against the input text.

It ships with a **reproducible benchmark** that compares several small models with a baseline (GPT-4o mini) on
quality, quote accuracy, consistency, latency and cost.

> Status and results: see `results/report_tables.md` (generated) and `REPORT.md` (written analysis).
> Every step, failure and decision is logged in the project journal.

---

## 1. What it returns

```json
{
  "summary": "The section describes training a ResNet-50 ...",
  "strengths": [{"point": "...", "quote": "exact text from the section"}],
  "issues": [{"point": "Hyperparameters were tuned on the test set (data leakage)", "severity": "major",
              "quote": "Hyperparameters were tuned on the test set to maximise performance.",
              "suggestion": "Tune on a separate validation set or use cross-validation."}],
  "suggested_improvements": ["...", "..."]
}
```
The API also returns `quote_check` (each quote marked exact / near_miss / fabricated) and `meta` (model, tokens,
latency, retries, fallback used).

## 2. How it works

```
section text ──► prompt (v2) ──► SLM via llama.cpp, JSON-schema constrained ──► parse + validate (Pydantic)
                                                                             │ invalid? retry with grammar
     long section? split into ~3,000-token chunks, review each, merge ◄──────┤
                                                                             ▼
                                         verify every quote against the input (exact / near-miss / fabricated)
                                         optional: snap near-miss quotes to the real text
                                         optional: escalate to a fallback model (e.g. GPT-4o mini)
```
Key files: `slm_analyzer/analyzer.py` (pipeline), `quotes.py` (quote checker), `schema.py` (output contract),
`prompts.py` (versioned prompts), `backends.py` (llama.cpp, Ollama, OpenAI-compatible APIs, replay of recorded
outputs), `service.py` (HTTP API + demo page).

## 3. Setup

Requirements: Python 3.10+, about 8 GB free RAM, 3-15 GB disk for models.

### Linux / macOS
```bash
git clone https://github.com/ManideepKarre/SLM-section-analyzer.git
cd SLM-section-analyzer
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt            # compiles llama.cpp for your CPU (5-10 min)
python scripts/download_models.py qwen3-4b # 2.5 GB; omit the name to fetch all six models
```

### Windows
Option A, llama.cpp in Python (same as the benchmark):
```powershell
python -m venv .venv; .venv\Scripts\activate
pip install llama-cpp-python --extra-index-url https://abetlen.github.io/llama-cpp-python/whl/cpu
pip install -r requirements.txt
python scripts/download_models.py qwen3-4b
```
Option B, Ollama (already installed on many laptops). Pull the **same GGUF file** the benchmark uses, so the
results are comparable:
```powershell
ollama pull hf.co/unsloth/Qwen3-4B-Instruct-2507-GGUF:Q4_K_M
```
Then set `model: "hf.co/unsloth/Qwen3-4B-Instruct-2507-GGUF:Q4_K_M"` under `ollama-qwen3-4b` in
`configs/models.yaml` and use `--model ollama-qwen3-4b` / `SLM_MODEL=ollama-qwen3-4b`.

## 4. Run the demo

```bash
# Web demo + API at http://localhost:8000
uvicorn slm_analyzer.service:app --port 8000        # SLM_MODEL=phi4-mini to switch model

# Command line
python -m slm_analyzer.cli --model qwen3-4b --file my_section.txt --title "Paper title" --section Methods

# API
curl -X POST localhost:8000/analyze -H "Content-Type: application/json" \
     -d '{"title":"...", "section_name":"Methods", "text":"..."}'
```
On a 4-core CPU one section takes roughly 1.5-3 minutes with a 4B model.

## 5. Reproduce the benchmark

```bash
python bench/fetch_papers.py --list data/papers.txt   # optional: data/sections is already in the repo
python bench/make_benchmark_set.py                    # builds the frozen set data/benchmark/set_v1.jsonl
bash scripts/run_full_benchmark.sh                    # ~10 h on 4 cores; resumable, re-run to continue
python bench/score.py                                 # -> results/summary.json + results/report_tables.md
```
Run a single model quickly: `python bench/run_bench.py --models qwen3-4b --runs 1 --items 2612.03912__results`.

### Add the GPT-4o mini baseline
Either run it live (costs well under USD 0.05 for the whole set):
```bash
export OPENAI_API_KEY=...          # Windows: $env:OPENAI_API_KEY="..."
python bench/run_bench.py --models gpt-4o-mini --runs 2
python bench/score.py --baseline gpt-4o-mini
```
or import recorded baseline outputs supplied by someone else:
```bash
python bench/import_baseline.py their_results.jsonl --id-field section_id --output-field output --name gpt-4o-mini
python bench/score.py --baseline gpt-4o-mini
```
Other API models (Gemini, any OpenAI-compatible endpoint) are configured the same way in `configs/models.yaml`.

### Use your own papers
Put sections in `data/sections/*.json` (fields: `id, paper_title, section_name, text`), list them in
`NATURAL` in `bench/make_benchmark_set.py`, and rebuild the set.

## 6. Metrics
Definitions are in [`docs/METRICS.md`](docs/METRICS.md): validity, quote accuracy (exact / near-miss / fabricated),
seeded-flaw recall, consistency across runs, agreement with baseline, latency, and cost under two scenarios
(own laptop vs rented CPU server).

## 7. Tests
```bash
pytest -q
```

## 8. Data and licences
Test sections are excerpts from open-access arXiv papers (IDs in `data/papers.txt`), used only for evaluation.
Each paper keeps its own licence; see its arXiv page. Model licences: Qwen (Apache 2.0), Phi-4-mini (MIT),
Gemma 3 (Gemma Terms of Use), Llama 3.2 (Llama 3.2 Community License).
