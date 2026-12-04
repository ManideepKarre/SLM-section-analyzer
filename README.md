# SLM Research-Paper Section Analyzer

A standalone service that reviews **one section of a research paper** with a **small open language model running
on a CPU** (no GPU, works offline). It returns structured JSON: a summary, strengths, issues with severity and a
suggested fix, exact supporting quotes, and overall improvements. Every quote is checked against the input text.

It ships with a **reproducible benchmark** that compares several small models with a baseline (GPT-4o mini) on
quality, quote accuracy, consistency, latency and cost.

> **New here? Start with [SUMMARY.md](SUMMARY.md)**, a one-page plain-English summary. Then
> [REPORT.md](REPORT.md) for the full analysis, [docs/GLOSSARY.md](docs/GLOSSARY.md) for terms, and
> [EXPERIMENT_LOG.md](EXPERIMENT_LOG.md), the project journal, where every step, failure and decision is logged.

## Demo

**Video (unlisted): https://youtu.be/yCeP_gcrEzU**

The service running on a Windows laptop through Ollama with `qwen3:4b-instruct-2507-q4_K_M`, offline and with no
API bill. On that laptop one short section took about 1.5 minutes. To run it yourself, see
[Run the demo on a Windows laptop](#run-the-demo-on-a-windows-laptop-ollama-no-compiling).

### Default settings of the service

| Setting | Default | Why |
|---|---|---|
| Model | Qwen3-4B-Instruct-2507, Q4_K_M GGUF (`SLM_MODEL=qwen3-4b`) | Best quote accuracy, consistency and judge score of the models tested ([why](docs/MODEL_SELECTION.md)) |
| Prompt | **v3** (`SLM_PROMPT=v3`) | The prompt used for the whole benchmark and the 25× repeatability test |
| Rule-based safety net | **off** (`SLM_RULES=0`) | See below |
| Temperature / seed | **0 / 0** (greedy decoding) | Same input → same output (25/25 identical in the repeatability test) |
| JSON grammar | on | Output always matches the schema |
| Quote repair | on | Near-miss quotes are snapped to the real text; the original is kept in `quote_original` |
| Result cache | on, folder `cache/` (`SLM_CACHE=off` to disable) | A repeated input returns the saved review instantly |
| Long sections | split above 3,000 tokens, reviewed per chunk, merged | One long call loses the end of the section (REPORT.md section 6) |

**Why v4 + rules is off by default.** v4 (section checklists + severity rules) plus the rule-based safety net
found more planted flaws on the tuning set (5/8 → 8/8), but on new, held-out sections the gain was small (0/12 →
2/12). It makes every review ~12% slower and raises more "major" issues, and its false-alarm rate was not
measured. The default stays the configuration that was fully benchmarked and repeatability-tested. Turn it on with
`SLM_PROMPT=v4 SLM_RULES=1` (CLI: `--prompt v4 --rules`) when catching more problems matters more than a few
extra false alarms. It is deterministic too (temperature 0; the rules are regular expressions).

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
section text + title + section name
   │
   ├─ same input and settings seen before? ──► return the saved review from cache/ (meta.cached = true)
   │
   ▼
prompt v3 (default; v4 optional)
   │   longer than ~3,000 tokens? → split into chunks, review each, merge, one summary call
   ▼
Qwen3-4B via llama.cpp on CPU · temperature 0 · JSON grammar (output always fits the schema)
   │   cut off? → retry with a bigger token budget · invalid? → retry / optional fallback model
   ▼
parse + validate (Pydantic)
   ▼
verify every quote against the section (exact / format-only / near-miss / fabricated)
   → [optional: merge rule-based findings (v4 + rules)] → snap near-miss quotes to the real text
   → save to cache → JSON response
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
`configs/models.yaml` and use `--model ollama-qwen3-4b` / `SLM_MODEL=ollama-qwen3-4b`. For a laptop with little
disk space, see **Demo (Windows laptop, Ollama, no compiling)** below.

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

## Run the demo on a Windows laptop (Ollama, no compiling)

This path needs no C++ compiler and fits on a laptop with about **2 GB free disk**. It was written for Windows
10/11 with PowerShell and has been run end to end on Mani's Windows laptop with `qwen3:4b-instruct-2507-q4_K_M`
(about 1.5 minutes per short section; see the [demo video](https://youtu.be/yCeP_gcrEzU) and journal entry 30).
Before that, it could not be run end-to-end from the cloud build machine (ollama.com is not
reachable there); the Ollama backend was checked with a mocked server and unit tests only.

**Disk budget:** Python packages ≈ 60 MB, the repo ≈ 20 MB, the model 1.4 GB (Qwen3-1.7B) or 2.5 GB (Qwen3-4B).
With ~2 GB free, use **Qwen3-1.7B**. It is the weaker model (78% exact quotes and 31% planted flaws found in
the benchmark, against 95% and 62% for Qwen3-4B), so say so in the demo. If you can free ~1.5 GB more, use
Qwen3-4B, the model the report recommends.

1. **Check free space** (PowerShell): `Get-PSDrive C`. Look at the "Free" column.
2. **Ollama.** It is already installed on your laptop. Make sure it runs: the llama icon is in the system tray,
   or run `ollama --version`. If it isn't installed, get the Windows installer from https://ollama.com/download.
   Optional: to store models on another drive, set a user environment variable `OLLAMA_MODELS=D:\ollama\models`
   and restart Ollama.
3. **Pull a model** (pick one):
   ```powershell
   ollama pull qwen3:1.7b                       # ~1.4 GB, fits in 2 GB free
   ollama pull qwen3:4b-instruct-2507-q4_K_M    # ~2.5 GB, needs ~3 GB free, better quality
   ```
4. **Get the code.** Use `git clone https://github.com/ManideepKarre/SLM-section-analyzer.git`, or on GitHub
   choose Code → Download ZIP and unzip it. Then `cd SLM-section-analyzer`.
5. **Python environment** (Python 3.10+ from python.org; tick "Add python.exe to PATH" when installing):
   ```powershell
   python -m venv .venv
   Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass   # only if activation is blocked
   .venv\Scripts\Activate.ps1
   pip install --no-cache-dir -r requirements-demo.txt          # no compiling; --no-cache-dir saves disk
   ```
6. **Start the service** with the model you pulled:
   ```powershell
   $env:SLM_MODEL = "ollama-qwen3-1.7b"      # or "ollama-qwen3-4b"
   uvicorn slm_analyzer.service:app --port 8000
   ```
   Open http://localhost:8000. Paste a section (for example `examples\sample_section.txt`), enter the title
   and section name, and press Analyze. A review takes about 1–3 minutes on a laptop CPU. The page shows the
   JSON with each quote marked as verified or not.
7. **Command line** (second PowerShell window, venv activated):
   ```powershell
   python -m slm_analyzer.cli --model ollama-qwen3-1.7b --file examples\sample_section.txt `
       --title "Language models don't add up identities" --section "Discussion and limitations"
   ```
8. **Clean up** afterwards if you need the space back: `ollama rm qwen3:1.7b`, then delete the folder.

Troubleshooting:
- `connection refused` on port 11434: Ollama isn't running. Start it from the Start menu or run `ollama serve`.
- `model not found`: the name in step 6 must match the model you pulled in step 3.
- Very slow first request: Ollama loads the model into RAM on the first call (10–30 s). Later calls are faster.
- `KeyError` for SLM_MODEL: use a key from `configs/models.yaml` (`ollama-qwen3-1.7b` or `ollama-qwen3-4b`).

## Deployment (backend on Railway, frontend on Netlify)

Not deployed or load-tested as part of this project: the Dockerfile was not built here, and nothing was deployed
to Railway or Netlify. The service, the CORS setting and the frontend configuration were tested locally. Treat
this as a recipe, not a verified production setup.

**Backend (Railway).** The repo has a `Dockerfile`: Python 3.12, llama-cpp-python (prebuilt CPU wheel, or a
compile as fallback), the service, and the Qwen3-4B GGUF baked into the image (~2.5 GB).
1. In Railway: New Project → Deploy from GitHub repo → this repo. Railway detects the Dockerfile.
2. Service settings → Resources: at least **4 vCPU and 6 GB RAM** (the model needs ~3 GB once loaded). That needs the
   Hobby plan or higher (Free/Trial allow 0.5–1 GB RAM).
3. Variables: `SLM_CORS_ORIGINS=https://<your-site>.netlify.app` (lets the frontend call the API). Optional:
   `SLM_PROMPT=v4`, `SLM_RULES=1`. For a smaller image, build with the argument `MODEL=qwen3-1.7b`.
4. Optional: attach a volume at `/app/cache` so cached reviews survive redeploys.
5. Check `https://<service>.up.railway.app/health`. The service itself also serves the demo page at `/`.

*Alternative with Ollama:* run the official `ollama/ollama` image as a second Railway service, pull the model
there (`ollama pull qwen3:4b-instruct-2507-q4_K_M`), and start this service with `SLM_MODEL=ollama-qwen3-4b`
and `SLM_OLLAMA_URL=http://<ollama-service>.railway.internal:11434`. Simpler model updates, one more service.

**Frontend (Netlify).** The demo page is a single static HTML file. `netlify.toml` copies it to `frontend/`.
1. Edit `frontend/config.js` to point at the backend: `window.SLM_API_BASE = "https://<service>.up.railway.app";`
2. In Netlify: Add new site → Import from Git → this repo. The build command and publish folder come from
   `netlify.toml`.
3. Without editing the file, `https://<site>.netlify.app/?api=https://<service>.up.railway.app` also works.

**Expected speed and cost on a CPU server.**
- Measured on a 4-vCPU cloud machine: **~190 s per section** (Qwen3-4B, p90 250 s); Qwen3-1.7B ~85 s. Railway
  vCPUs are shared, so expect similar or slower times. More vCPUs help prompt reading a lot, but generation only
  modestly, because it is limited by memory bandwidth. Estimate (not measured): 8 vCPU ≈ 1.5–2 min per section.
- One request at a time per instance (a lock protects the model). Throughput ≈ 18–20 sections per hour per
  4-vCPU instance. Scale with replicas.
- Railway list prices: $20 per vCPU-month and $10 per GB-RAM-month, billed per second
  (docs.railway.com/pricing/plans, read 2026-12-03). Busy all the time, 4 vCPU + 6 GB ≈ **$0.01 per section**,
  about 18× GPT-4o mini's $0.000586. Idle, the loaded model still holds RAM (~3–4 GB ≈ $30–40 per month).
  Same conclusion as REPORT.md: a CPU server is not the cheap option; the cost case is privacy and offline use.
- Cached reviews return in milliseconds.

## How to read the results

Read in this order:
1. **[SUMMARY.md](SUMMARY.md)**: the answer and five key numbers on one page.
2. **[REPORT.md](REPORT.md)**: section 1 answers the central question; section 3 has all comparison tables;
   sections 4–6 cover the improvement round, repeatability, long sections and fallbacks.
3. **[docs/FAILURE_CASES.md](docs/FAILURE_CASES.md)**: real examples of each failure type, by section id.
4. **`results/viewer.html`**: open it in a browser to read every model's review of every section side by side,
   with each quote marked.
5. **[EXPERIMENT_LOG.md](EXPERIMENT_LOG.md)**: the project journal, how each number was produced, including what went wrong.

What the tables mean (all generated by `bench/score.py` into `results/report_tables.md`; terms in
[docs/GLOSSARY.md](docs/GLOSSARY.md)):

| Table | One row = | Columns to look at first | Higher is better? |
|---|---|---|---|
| Quality and reliability | one model over all its runs | *Quotes exact %* (quotes copied word for word), *Seeded flaws found %* (planted problems caught), *Valid JSON %* | yes |
| Consistency across repeated runs | one model, its runs compared in pairs | *Issue overlap F1* (share of issues that reappear with another seed) | yes |
| Agreement with baseline | one local model vs GPT-4o mini | *Baseline issues recovered* (how many of GPT-4o mini's issues it also raised) | yes, but low values don't mean wrong |
| Speed and cost | one model | *Latency mean s* (seconds per section), cost per section | no, lower is better |
| Blind judge scores | one model, rated 1–5 by GPT-5 mini without knowing which model wrote it | *Mean*, *Invalid issues / review* | yes for scores, no for invalid issues |

Other result files: `results/cost_analysis.md` (break-even), `results/improve/comparison.md` (before/after),
`results/repeatability/report.md`, `results/long_sections/report.md`, `results/fallback/report.md`,
`results/chem/report_tables.md` (chemistry sections). The raw outputs behind every number are in `results/raw/`
(one JSON line per model call, failures included).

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
