# Report: can a small open model on a CPU replace GPT-4o mini for section reviews?

**Scope.** A service that reviews one research-paper section and returns JSON (summary, strengths, issues with
severity, exact supporting quotes, suggested improvements). Six open models ran CPU-only through llama.cpp and
were compared with Scivalon's baseline, OpenAI GPT-4o mini, on the same 16 sections (12 real arXiv sections and
4 copies with planted flaws). Each model ran 2 times; Qwen3-4B ran 3 times; Qwen2.5-7B ran once. Everything below
comes from stored outputs (`results/raw/`) and can be recomputed with `python bench/score.py --baseline gpt-4o-mini`.

## 1. Answer to the central question

> *Can an SLM cut cost by at least 80% while keeping quality reliable?*

**Quality: yes, mostly. Cost: about $0 per review for Scivalon when it runs on the customer's device.**

- **Cost.** About **$0 per review for Scivalon when it runs on the customer's device**: no API bill and no
  server, a 100% cut in Scivalon's marginal cost (GPT-4o mini: $0.000586 per section at list price). The customer
  needs a machine with ~3 GB free RAM and 2–3 minutes per section. On a rented server or counting the customer's
  electricity it is not cheaper than GPT-4o mini; see section 3.
- **Quality.** Qwen3-4B (4-bit, CPU) matches GPT-4o mini on quote accuracy (94.7% exact for both) and beats it
  on consistency (issue overlap between runs 0.62 vs 0.45) and on the blind AI-judge mean (4.31 vs 3.84 out of 5;
  more specific and more useful). It is worse on two things that matter. It raises more invalid issues (0.69 vs
  0.25 per review, mostly claiming something is missing when the section has it), and it finds fewer planted
  flaws (62.5% vs 75%). JSON validity is 100% for every model thanks to grammar-constrained decoding.
- **Why:** GPT-4o mini is very cheap per token and fast because it runs on GPUs in OpenAI's data centres that
  serve many requests at once. A 4B model on a CPU writes about 4.5
  tokens per second, and a review is ~850 tokens. The cost case for local models is privacy, offline use and no
  per-token bill, not price per review on CPU.

- **Repeatability:** the service is deterministic by default. The same section gave byte-identical reviews
  25/25 times (10/10 for a long section) without the cache, and 25/25 with it (section 5).
- **Chemistry/materials (Scivalon's focus):** on 3 extra sections Qwen3-4B's quotes drop to 71.8% exact (vs 92.7%
  for GPT-4o mini) because it rewrites chemical notation. This is the clearest quality gap for that domain.

**Recommendation.** Use Qwen3-4B-Instruct-2507 (Q4_K_M) where data must stay local, the hardware already
exists and minutes per section are acceptable (overnight batches, privacy-sensitive manuscripts). Keep GPT-4o mini
(or its Batch API, at half price) where cost per review is the main criterion. To actually reach −80%, the work
must run on a GPU or on much faster hardware (see section 9).

## 2. Setup

| Item | Value |
|---|---|
| Hardware | Cloud container, 4 vCPU (Intel Xeon), no GPU, 16 GB RAM |
| Runtime | llama.cpp via llama-cpp-python, GGUF Q4_K_M, grammar-constrained JSON (hand-written GBNF) |
| Models | Qwen3-4B-Instruct-2507, Phi-4-mini, Gemma 3 4B, Llama 3.2 3B, Qwen3-1.7B, Qwen2.5-7B ([why](docs/MODEL_SELECTION.md)) |
| Baseline | GPT-4o mini via the OpenAI API, same prompt, same JSON schema (strict mode) |
| Data | 12 sections from 5 open-access arXiv papers (methods, results, discussion, introduction) + 4 seeded copies with 8 planted flaws |
| Prompt | v3 (benchmark); v4 tested in the improvement round |
| Sampling | temperature 0.2, seeds 0/1/2 per run (to measure consistency); the service itself defaults to temperature 0 |

Metric definitions: [docs/METRICS.md](docs/METRICS.md).

### How the service works

```mermaid
flowchart LR
    A[Section text<br/>+ title + section name] --> C{Seen before?<br/>cache}
    C -- yes --> R[Saved review<br/>identical output]
    C -- no --> P[Prompt v3<br/>chunks if > 3,000 tokens]
    P --> M[Qwen3-4B on CPU<br/>llama.cpp, temperature 0,<br/>JSON grammar]
    M --> V{Valid JSON?}
    V -- no --> F[Retry / fallback model]
    F --> Q
    V -- yes --> Q[Check every quote<br/>against the text]
    Q --> S[Snap near-misses,<br/>save to cache]
    S --> O[JSON review<br/>+ quote check + meta]
```

## 3. Results

### Quality and reliability

| Model | Valid JSON | Quotes exact | Fabricated quotes | Exact after repair | Planted flaws found | ...as major | Issues/review |
|---|---|---|---|---|---|---|---|
| **qwen3-4b** | 100% | **94.7%** | 1.1% | **98.2%** | 62.5% (24) | 58.3% | 3.7 |
| gpt-4o-mini (baseline) | 100% | **94.7%** | 1.0% | 97.6% | **75.0%** (16) | **68.8%** | 3.5 |
| gemma3-4b | 100% | 84.8% | 9.1% | 89.1% | **75.0%** (16) | 56.2% | 4.2 |
| qwen2.5-7b (1 run) | 100% | 88.1% | 3.0% | 94.0% | 50.0% (8) | 50.0% | 2.6 |
| phi4-mini | 100% | 83.6% | 5.0% | 92.1% | 56.2% (16) | 37.5% | 2.2 |
| llama3.2-3b | 100% | 84.8% | 4.6% | 92.7% | 37.5% (16) | 18.8% | 3.7 |
| qwen3-1.7b | 100% | 78.1% | 7.1% | 89.0% | 31.2% (16) | 25.0% | 2.7 |

(n) = number of planted-flaw chances (flaws × runs). With so few, one flaw is 4–12 points: treat differences
under ~25 points as noise.

### Blind AI-judge scores (GPT-5 mini, 1–5, run 0, model names hidden)

| Model | Correctness | Specificity | Usefulness | Coverage | Mean | Invalid issues / review |
|---|---|---|---|---|---|---|
| **qwen3-4b** | 4.38 | **4.81** | **4.75** | **3.31** | **4.31** | 0.69 |
| gemma3-4b | 4.56 | 4.50 | 4.44 | 3.19 | 4.17 | 0.44 |
| gpt-4o-mini | **4.69** | 3.94 | 4.06 | 2.69 | 3.84 | **0.25** |
| phi4-mini | 4.38 | 3.75 | 3.69 | 2.50 | 3.58 | 0.38 |
| llama3.2-3b | 3.75 | 2.88 | 3.25 | 2.31 | 3.05 | 1.13 |
| qwen3-1.7b | 2.88 | 3.13 | 2.94 | 2.13 | 2.77 | 1.50 |

Caveat: the judge is an OpenAI model, like the baseline (possible self-preference, which would favour the
baseline), and it also likes longer, more detailed reviews (which favours Qwen3-4B). Treat it as one signal
next to planted-flaw recall and the failure analysis.

### Consistency across runs (different seeds, temperature 0.2)

| Model | Issue overlap F1 | Summary similarity | Avg. difference in number of issues |
|---|---|---|---|
| **qwen3-4b** | **0.62** | 0.73 | **0.25** |
| gpt-4o-mini | 0.45 | **0.77** | 0.44 |
| gemma3-4b | 0.44 | 0.75 | 0.38 |
| qwen3-1.7b | 0.41 | 0.71 | 0.44 |
| phi4-mini | 0.37 | 0.55 | 0.31 |
| llama3.2-3b | 0.35 | 0.67 | 0.81 |

### Agreement with the baseline

About a third of GPT-4o mini's issues are also raised by Qwen3-4B (0.34), and 28% of Qwen3-4B's issues are also
in the baseline review. Low agreement doesn't mean either is wrong: both models find different, often valid,
problems (see the judge's coverage scores, which are low for every model).

### Chemistry and materials sections (Scivalon's focus)

Three extra sections from two recent open-access papers, both runs at the benchmark settings (temperature 0.2,
2 runs, `data/benchmark/chem_v1.jsonl`, `results/chem/`): the experimental/computational details of a molecular
crystal electrolyte paper (2611.35418; MLIP, NEB and MD settings), and the results and discussion of an
electrolyte-additive discovery paper (2611.40689; Li-metal battery chemistry, ΔE values, Spearman ρ). No planted
flaws, so this measures quote accuracy, consistency, speed and cost, not recall.

| Model | Valid | Quotes exact | Near-miss | Fabricated | Exact after repair | Issue overlap between runs | s/section | Cost/section |
|---|---|---|---|---|---|---|---|---|
| gpt-4o-mini | 6/6 | **92.7%** | 7.3% | 0% | **100%** | 0.17 | 9.8 | $0.00081 (API) |
| qwen3-4b | 6/6 | 71.8% | 12.8% | 7.7% | 84.6% | **0.54** | 203 | $0.00091 (laptop) / $0.0077 (server) |

- **Chemistry is harder for Qwen3-4B's quotes:** 71.8% exact vs 94.7% on the main set. The misses come from
  chemical notation. The model rewrites `ΔE_red(Li+)≥1.5 V` or the LaTeX `\mathrm{Li}^{+}` form, drops a word
  from a long sentence, or once uses the paper title as a quote. GPT-4o mini copies such notation more faithfully.
  Every non-exact quote was detected; repair fixes the near-misses but not the 7.7% fabricated ones.
- The issues raised are substantive and specific in both models (for example "MLIP fine-tuned on 3,008 PBE+D3
  configurations is presented without validation", "LUMO energy barely tracks CE gains, ρ=0.18"). No judge was
  run on these sections.
- Qwen3-4B is again more consistent between runs (0.54 vs 0.17 issue overlap). Numbers rest on 3 sections × 2 runs.
- Recommendation for Scivalon's chemistry use: keep quote verification on (it already is), and treat
  chemical-notation quotes as the main weak point to fix next: normalise sub/superscripts and Unicode vs LaTeX
  notation before comparing, and add chemistry text to any fine-tuning data.

### Speed and cost

![Cost per 1,000 sections vs quote accuracy and planted flaws found, every model and GPT-4o mini](docs/img/cost_vs_quality.png)

*Every local model sits far to the right of the shaded −80% target, and no model is both cheaper and better than
GPT-4o mini. Qwen3-4B matches GPT-4o mini on quotes but costs more per section on a laptop's electricity; Gemma 3
matches it on planted flaws. Generated by `bench/make_chart.py` from `results/summary.json`.*


| Model | Mean s/section | p90 s | Output tokens | Output tok/s | Laptop $/1k sections | vs API | Server $/1k | vs API |
|---|---|---|---|---|---|---|---|---|
| gpt-4o-mini (API) | 7.6 | 8.3 | 564 | 75 | $0.586 (API) | – | – | – |
| qwen3-1.7b | 83 | 101 | 618 | 7.5 | $0.371 | **−37%** | $3.16 | +440% |
| phi4-mini | 107 | 145 | 450 | 4.3 | $0.480 | −18% | $4.09 | +598% |
| llama3.2-3b | 108 | 149 | 572 | 5.4 | $0.481 | −18% | $4.10 | +600% |
| qwen2.5-7b | 131 | 168 | 401 | 3.1 | $0.585 | 0% | $4.98 | +751% |
| gemma3-4b | 189 | 226 | 794 | 4.2 | $0.843 | +44% | $7.18 | +1125% |
| qwen3-4b | 191 | 249 | 850 | 4.5 | $0.854 | +46% | $7.27 | +1141% |

Cost model and assumptions (full detail in `results/cost_analysis.md`):
- **Scenario 0, user's own device, cost to Scivalon:** ≈ $0 per review (software distribution and support
  aside). The electricity is the user's (Scenario A).
- **Scenario A, user's own device:** the hardware is already paid for, so the marginal cost is electricity:
  time × 35 W extra (an estimate, not measured) × €0.396/kWh (German household average 2025) × 1.16 $/€.
- **Scenario B, rented server:** Hetzner CCX23 (4 dedicated vCPU, 16 GB) at €0.1178/h = $0.137/h, assumed 100%
  busy. Any idle time makes it more expensive. AWS c7i.xlarge would be $0.1785/h.
- **API:** GPT-4o mini list price $0.15 / $0.60 per million input/output tokens, measured token counts. The
  Batch API halves this, which makes the target harder still.
- Excluded: hardware purchase, maintenance, engineering time.

What this means for Qwen3-4B (191 s per section; the 80% target is ≤ $0.000117 per section):
- **Laptop the customer already owns (Scenario A):** $0.000854 per section, **46% more expensive** than the API.
  An 80% cut needs ≤ 26 s per section.
- **Rented 4-vCPU server (Scenario B):** $0.0073 per section, **about 12× the API cost**. An 80% cut needs
  ≤ 3.1 s per section.
- The fastest small model (Qwen3-1.7B, 83 s) is 37% cheaper than the API on a laptop's electricity, but its
  quality is clearly lower (78% exact quotes, judge 2.77/5).

## 4. Improvement round (Qwen3-4B, no fine-tuning, CPU only)

**Goal:** miss fewer important issues. **What changed** (all in the repo, switchable):
1. **Prompt v4** (`slm_analyzer/prompts.py`): v3 plus a checklist picked by section type. Methods: temperatures,
   times, amounts and ratios, sample size, controls, statistics, data splits. Results: uncertainty and error
   bars, number of runs, overclaiming, figure references. Discussion and introduction have their own lists.
2. **Severity rules:** missing information needed to reproduce = major; overclaiming = major; leakage or data
   removal = major.
3. **Rule-based safety net** (`slm_analyzer/rules.py`): regular expressions for overclaiming words, causal claims
   next to correlation words, single run/seed, tuning on the test set, data removed for not fitting, process steps
   without temperature or time, and result numbers without uncertainty. Findings are merged with an exact quote.
   If the model already raised the sentence, its severity is upgraded; otherwise the finding is added as
   `source: "rule"`.
4. **Two-step mode** (optional): a short checklist call first, whose answers are passed into the review call.

**Honesty protocol:** v4 and the rules were frozen (commit `27c16e7`) *before* the held-out set existed. The
held-out set has 6 sections from 2 papers never used during development, with 6 planted flaws in new wording
and of new types, including two *deletions* (a growth rate and a cooling rate removed from the methods). The
rules were not changed afterwards. "v4 prompt only" is derived from the v4+rules runs by removing rule-added
issues and undoing rule severity upgrades (exact, because rules run after the model and never change its text).

| Set | Variant | Planted flaws found | ...as major | Quotes exact* | Issues/review | Major/review | s/section |
|---|---|---|---|---|---|---|---|
| Tuning (16 sections) | v3 (before), all 3 runs | 15/24 (62.5%) | 14/24 | 94.7% | 3.69 | 1.69 | 191 |
| | v4 prompt only (1 run) | 6/8 (75%) | 6/8 | 95.0% | 4.06 | 2.56 | 198 |
| | **v4 + rules** (1 run) | **8/8 (100%)** | **8/8** | 95.0% | 4.38 | 2.69 | 198 |
| Held-out (6 sections, runs 0+1) | v3 (before) | 0/12 (0%) | 0/12 | 71.0% | 3.50 | 1.58 | 173 |
| | v4 prompt only | 2/12 (17%) | 2/12 | 74.7% | 4.00 | 2.50 | 194 |
| | v4 + rules | 2/12 (17%) | 2/12 | 74.7% | 4.33 | 2.67 | 194 |
| | v4 + rules + two-step (run 0) | 2/6 (33%) | 2/6 | 77.8% | 4.33 | 2.67 | 265 |

\* The model's own quotes before repair, scored with the final quote checker (the same numbers as section 3);
rule quotes are excluded (exact by construction). Held-out quotes are lower for every variant because one paper
is full of LaTeX chemistry notation. v4 ran once on the tuning set; v3 on the same seed (run 0 only) also found
5/8, so the comparison holds run for run.

**What this shows:** the held-out gain (**0/12 → 2/12**, +17 points) is **much smaller** than the tuning-set
gain (**5/8 → 8/8** on the same seed, +38 points). The tuning-set number overstates the improvement, and the held-out number is the
one to quote.

- On the tuning set, everything looks solved (8/8). Most of the gain comes from the rules, and they were written
  with that wording in view. **The tuning-set number is inflated by construction.**
- On held-out text the gain is real but small: 0 → 2 of 12 planted flaws. Only "This improvement over ipTM was
  highly significant" (no test reported) was found reliably, by the v4 prompt in both runs. The rules added
  nothing: none of the new wordings matched their patterns. Two-step also found the deleted growth rate once, at
  +37% time.
- Still missed on held-out: the deleted cooling rate, "can be used in drug discovery without any further
  experimental validation" (a deployment overclaim), a vague exclusion ("systems where the models disagreed
  strongly ... were left out"), and a cutoff "fixed at the value that gave the best accuracy on the evaluation
  systems" (tuning on the evaluation data).
- v4 makes the model raise more issues and more majors (1.6 → 2.5 major per review). Not all are right. One
  example: "melting temperature not specified" where the text says "above the melting point". The false-positive
  rate wasn't measured by the judge for v4.
- Cost: +12% time for v4 (longer prompt, slightly longer output), +53% for two-step.

**Decision:** The service keeps v3 as the default, so it matches the benchmarked and repeatability-tested
configuration. v4 + rules can be switched on with `SLM_PROMPT=v4 SLM_RULES=1` (CLI: `--prompt v4 --rules`).
Recommendation: use v4 + rules when recall matters more than a few extra false alarms. The rule findings are
cheap, exact, labelled `source: "rule"` and easy to filter. Prompting and regexes alone won't close the gap on
quiet methodological flaws. That needs a stronger model or fine-tuning (section 9).

## 5. Repeatability

Kickoff requirement: analysing the same section 25 times must give the same output. Two separate questions:

**Service repeatability (same input, same settings).** The service now defaults to temperature 0 (greedy
decoding), seed 0, a fixed prompt version and one model file. In this mode the llama.cpp state is reset before
every call, so earlier requests can't influence the next. A result cache (`cache/`, keyed by a SHA-256 of
text + title + section name + model file + prompt version + all settings) returns the saved review for a
repeated input, with `meta.cached = true`. Test (`bench/repeatability_test.py`, `results/repeatability/report.md`),
Qwen3-4B. "Identical" means the review JSON is byte-for-byte equal:

| Section | Chunks | Cache off: identical | Cache on: identical | Cache hits | s/call, off → on |
|---|---|---|---|---|---|
| 2612.01930 discussion & limitations | 1 | **25/25** | **25/25** | 24 of 25 | 109 → 4.4* |
| 2612.03912 results | 1 | **25/25** | **25/25** | 24 of 25 | 164 → 6.4* |
| 2611.35482 results & discussion (long) | 2 | **10/10** | **25/25** | 24 of 25 | 334 → 13.7* |

\* Average over 25 calls, including the first, which runs the model. A cache hit itself takes milliseconds.

The long section got 10 uncached runs instead of 25 to fit the time budget: 25 would have taken ~2.3 hours of CPU.
**Result: 25/25 (10/10 for the long section) even without the cache.** Greedy decoding on the same CPU, with the
same llama.cpp build and model file, is deterministic. The cache then makes it independent of those conditions
too: another CPU type, another llama.cpp version or thread count could change floating-point rounding and so the
output, but a cached review never changes.

**Model stability across seeds (an honest limitation).** Determinism means *the same settings give the same
answer*. It doesn't mean the answer is *the* answer. In the benchmark, runs with different seeds at temperature
0.2 shared only about 62% of their issues (issue overlap F1 0.62 for Qwen3-4B; 0.45 for GPT-4o mini). So the
deterministic review is one sample of what the model could say. Any single review can miss an issue that another
seed would have raised. Fixing the seed hides that variation from the user; it doesn't remove it. Ways to reduce
it: merge reviews from several seeds (costs N times the time), a stronger or fine-tuned model, and the
rule-based checks, which are deterministic by construction.

## 6. Long sections and fallbacks

### Long sections (`bench/long_section_test.py`, `results/long_sections/report.md`)

Three sections above the 3,000-token chunk limit (3.1K, 3.2K and 7.7K tokens). One flaw was planted at the very
end of each: *"Measurements that did not follow the expected trend were removed before the final analysis shown
here."* Each was reviewed with Qwen3-4B (v3, temperature 0) in two ways: **chunked** (the normal service path:
split on paragraphs, review each chunk, deterministic merge, one summary call) and **whole** (one call with the
context raised to 12K tokens).

| Section | Tokens | Mode | Chunks | Valid | Quotes exact | Exact or format-only | Planted flaw at the end found | Time s |
|---|---|---|---|---|---|---|---|---|
| 2610.25295 results & discussion | 7,691 | chunked | 3 | yes | 4/10 | 6/10 | no | 778 |
| | | whole | 1 | yes | 7/7 | 7/7 | no | 525 |
| 2611.35482 results & discussion | 3,210 | chunked | 2 | yes | 7/10 | 10/10 | yes (minor) | 323 |
| | | whole | 1 | yes | 2/5 | 5/5 | no | 247 |
| 2611.38426 methods | 3,069 | chunked | 2 | yes | 9/10 | 9/10 | yes (major) | 310 |
| | | whole | 1 | yes | 7/7 | 7/7 | no | 255 |

- **Valid output: 6/6.** Chunking never broke the JSON.
- **Late content:** chunking found the flaw at the end in 2 of 3 sections; the whole-section call found it in
  0 of 3. In one long call, the model's issues cluster in the first two-thirds of the text. Each chunk gets the
  model's full attention.
- **Quotes:** mostly fine. The non-exact quotes are LaTeX damage (for example `\rho` written as `\ho`, because
  `\r` was read as an escape), not quotes lost across chunk borders. The 7.7K-token section is the worst case
  in both modes.
- **Cost of chunking:** 25–48% more time (one call per chunk plus a summary call), and more issues (6 vs 3–4,
  capped at 6 by the merge).
- **Known limit:** a problem that needs two distant paragraphs together (a number in one chunk contradicting
  another chunk) can't be seen by any single chunk. Not tested here.

### Fallbacks (`bench/fallback_test.py`, `tests/test_fallback.py`, `results/fallback/report.md`)

The fallback chain is: (1) if the output was cut off, retry with 1.5× the token budget; (2) if grammar was off,
retry the same model with grammar-constrained decoding; (3) optionally escalate to another backend, if the
review is still invalid or its quote accuracy is below a threshold. To show each trigger, a backend that fails on
purpose was used as the primary model, with the real Qwen3-4B as the fallback:

| Forced failure | What happened | Final result |
|---|---|---|
| Prose instead of JSON | invalid → grammar retry, still invalid → escalated | valid, 5/5 exact quotes |
| JSON cut off at the token limit | cut off → retry with bigger budget, still cut off → escalated | valid, 5/5 exact |
| Valid JSON, wrong schema | invalid → escalated | valid, 5/5 exact |
| Made-up quotes (accuracy below 60%) | parsed fine, quote check failed → escalated | valid, 5/5 exact |

**How often fallbacks were needed in the real runs:** never with the grammar on (0 retries in 208 local-model
calls plus 46 improvement-round calls). In the no-grammar ablation, 4 of 16 sections needed the grammar retry,
and all 4 then succeeded. Escalation was not enabled in the benchmark. In production it would be the hook for a
cascade to GPT-4o mini (section 9).

## 7. Failure cases

Summarised here; examples with section ids in [docs/FAILURE_CASES.md](docs/FAILURE_CASES.md).

| Failure (brief) | Status |
|---|---|
| Invalid output | Fixed. Iteration 1 had 3/16 cut-off outputs; grammar length limits + truncation retry → 0 of 208 local calls invalid |
| Generic comments | Mitigated for Qwen3-4B (judge specificity 4.8/5); common for Phi and Llama ("lacks clarity on X") |
| Missed important content | Open. Loud overclaims are found 100% of the time; quiet method gaps ("single run", "tuned on the test set") mostly missed by every model, GPT-4o mini included |
| Wrong "missing" claims | Open. Main gap to GPT-4o mini (0.69 vs 0.25 invalid issues per review) |
| Lost context in long sections | Mitigated. Chunking kept output valid (6/6) and found a flaw at the very end in 2/3 sections vs 0/3 for one long call; cross-chunk problems remain invisible |
| Made-up quotes | Mitigated. Every quote is verified; Qwen3-4B 1.1% fabricated; near-misses repaired (98.2% exact) |

## 8. Limitations

- **Small test set.** 16 sections from 5 papers (statistics, ML, epidemiology, imaging, LLM evaluation) plus a
  6-section held-out set. Planted-flaw numbers rest on 8 + 6 flaws. Enough to see large differences, not small ones.
- **Planted flaws are artificial.** They are single inserted sentences. Real flaws are usually subtler and
  spread over several paragraphs.
- **Automatic quality metrics.** No human expert rated the reviews. The judge is another LLM, with the biases
  noted above.
- **Benchmark hardware is a cloud container, not a laptop.** Speed on Mani's laptop will differ, and the 35 W
  power figure is an estimate.
- **Baseline at list price.** Batch or cached prompts would make GPT-4o mini cheaper still.
- **Section splitting** was tuned on arXiv HTML. One economics paper produced no usable sections.
- **Ollama path** (the Windows demo) was tested with a mocked server only.

## 9. Next steps

1. **Throughput before anything else.** Cost is the blocker. Options: batch several sections per model load
   (llama.cpp parallel slots), a shorter output format (fewer tokens = proportionally cheaper), speculative
   decoding with Qwen3-0.6B as draft model, or a cheap GPU (a T4-class card makes a 4B model ~10–20× faster).
2. **Cascade.** Run the SLM first and send a section to GPT-4o mini only when the checks fail (quote accuracy,
   rule findings without a matching model issue). The fallback hook already exists (`fallback_quote_threshold`).
3. **Fine-tuning with a GPU** (LoRA on Qwen3-4B) with a few thousand expert or GPT-generated reviews. Target the
   two measured weaknesses: wrong "missing" claims and quiet method gaps. Also teach shorter output, which
   directly cuts CPU time.
4. **"Missing" verification pass.** Before keeping an issue that says something is missing, search the section
   for it (keywords or a small second call). This attacks the main quality gap.
5. **Human review** of a sample of reviews by domain experts, to calibrate the automatic metrics.
6. **Real-laptop run** of the Ollama demo path, measuring time and power with a meter.
7. **Compare against the latest free/cheap models from Anthropic and Google** with the same benchmark: the
   current Gemini Flash-Lite (has a free API tier; `gemini-flash-lite` is already in `configs/models.yaml` and
   needs only `GEMINI_API_KEY`) and the current smallest Claude model (Haiku). The Claude API has no free tier,
   so this means its lowest-price model. Claude can be reached through Anthropic's OpenAI-compatible endpoint, so
   it needs one new entry in `configs/models.yaml`, plus a check that strict JSON schemas are supported.
