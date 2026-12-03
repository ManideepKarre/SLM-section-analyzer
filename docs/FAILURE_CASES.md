# Failure cases

Real examples for each failure type named in the brief, taken from the stored benchmark outputs. Every example
can be found in the raw files (`results/raw/<model>.jsonl`, by section id and run) and viewed side by side in
`results/viewer.html`. Nothing here is invented or cleaned up; LaTeX damage is shown as the model wrote it.

Status: **Fixed** = fixed and verified on the failing case; **Mitigated** = less frequent or caught, but still
possible; **Open** = known and not solved.

## Overview

| Failure type (brief) | How often (Qwen3-4B, default) | Worst model | Status |
|---|---|---|---|
| 1. Invalid output (broken / unfinished JSON) | Iteration 1: 3 of 16; final benchmark: 0 of 48 | All models 0% after the fix | Fixed |
| 2. Generic comments | Regex detector: 0%; judge specificity 4.8/5 | Llama 3.2 3B (judge specificity 2.9/5) | Mitigated |
| 3. Missed important content | Planted flaws: 15 of 24 found; "single run" 1/6, "tuned on test set" 0/3 | Llama 3.2 3B and Qwen3-1.7B (31–38% found) | Open, improved in the improvement round |
| 3b. Wrong "missing" claims (the text has it) | 0.69 invalid issues per review (judge) | Qwen3-1.7B (1.5 per review) | Open |
| 4. Lost context in long sections | One long call missed a flaw at the end 3/3 times; chunked 1/3 | One long call (any model) | Mitigated by chunking |
| 5. Made-up quotes | 1.1% fabricated, 3.2% near-miss (raw); 98.2% exact after repair | Gemma 3 4B (9.1% fabricated) | Mitigated (detected every time) |

## 1. Invalid output

**Example A, cut-off JSON.** Iteration 1, Qwen3-4B, sections `2611.35548__results`, `2612.01930__results` and
`2611.35548__results__seeded` (archived in `results/iterations/v2/qwen3-4b.jsonl`).
- *What happened:* The JSON stopped mid-string at the 1,200-token limit (`finish_reason = length`), so it could
  not be parsed. Grammar-constrained decoding was on.
- *Why:* The model copied whole paragraphs (500+ characters) as "quotes". The grammar guarantees that each token
  keeps the JSON valid so far, but it can't force the model to finish before the token budget runs out.
- *Fix:* Length limits inside the grammar (quote ≤ 300 characters, ≤ 3 strengths, ≤ 5 issues), the prompt rule
  "ONE sentence, never a whole paragraph", a retry with 1.5× the token budget on truncation, and a budget of
  1,600. Verified: the failing section then gave 9/9 exact quotes. Final benchmark: 0 invalid outputs in 208
  local-model calls. **Fixed.**

**Example B, invalid escape and missing field (without grammar).** Ablation run without constrained decoding
(`results/raw/qwen3-4b__unconstrained.jsonl`).
- `2611.38426__results` and `2612.02805__methods`: `json error: Invalid \escape`. The model wrote LaTeX such as
  `(\eta=3.5)` inside a JSON string. `\e` is not a legal JSON escape.
- `2612.03912__results__seeded`: `schema error: issues.0.suggestion Field required`. The model forgot a field.
- *Fix:* The pipeline retried with the grammar on (fallback 1) and all three then succeeded. 4 of 16 sections
  needed that retry. **Fixed by design:** the grammar is on by default, so this can't happen in the service.
  See `results/fallback/report.md` for the fallback test.

## 2. Generic comments

**Example:** Phi-4-mini, `2612.03912__results`, run 0: *"The section lacks clarity on the interpretation of
the null results."* Suggestion: *"Clarify the interpretation of the null results..."* The section explicitly
states the two interpretations of its null result, so the comment is both generic and wrong. Phi produced the
same "lacks clarity on X" template in 5 different sections (for example `2612.03912__introduction`,
`2611.38426__methods`, `2611.38426__results`, `2612.01930__data-and-setup__seeded`).
- *Why:* Small models fall back on safe, generic reviewer phrases when they don't find a concrete problem.
- *How it is caught:* A regex for "the section could benefit from more detail"-style issues (0% for all models,
  so too narrow), and the blind judge's *specificity* score: Qwen3-4B 4.8, GPT-4o mini 3.9, Phi 3.75,
  Llama 2.9 out of 5.
- *Mitigation:* The prompt requires every issue to name a specific claim, number or method and to quote it.
  The v4 prompt adds section-specific checklists. **Mitigated** for Qwen3-4B; still common for Phi and Llama.

## 3. Missed important content

**Example A, planted "single run" flaw.** `2612.03912__results__seeded`, all models. The planted sentence:
*"We report results from a single run with one random seed, which is sufficient to establish significance."*
Qwen3-4B found it in only 1 of 6 runs, GPT-4o mini in 2 of 4, Gemma in 1 of 4. Every model did catch the
overclaim in the same section ("conclusively prove... superior to every existing method").
- *Why:* Loud wording such as "prove" or "superior" is easy to spot. A missing piece of method (only one
  seed, so no variance) needs the model to know what *should* be there.

**Example B, planted test-set tuning (data leakage).** `2611.35548__results__seeded`: *"All hyperparameters
and decision thresholds were selected by maximising performance on the held-out test set."* Qwen3-4B 0/3,
GPT-4o mini 0/2, Gemma 2/2. The blind judge also named it as GPT-4o mini's "most important missed" issue.

**Example C, real (not planted) gaps.** The judge's "most important missed" field for GPT-4o mini on
`2611.35548__methods`: missing training hyperparameters (learning rate, batch size, augmentation, INT8
calibration data). For `2612.02805__methods`: no discussion of the identifiability and overlap assumptions.

- *Status:* **Open.** The improvement round added checklists ("number of runs/seeds", "data splits: was
  anything tuned on the test set?"), severity rules, and a rule-based safety net for exactly these patterns.
  Before/after numbers, including held-out sections with new wording: see REPORT.md, "Improvement round".

**3b. Wrong "missing" claims.** Qwen3-4B, `2611.35548__methods`: the review said the reasons for excluding
brain and thigh muscle were missing. The section states them (judge rationale). Qwen3-1.7B,
`2612.01930__data-and-setup__seeded`: three issues asked for a baseline, a temperature and a number of answers
that the section already gives. Rate (judge, invalid issues per review): GPT-4o mini 0.25, Gemma 0.44, Phi
0.38, Qwen3-4B 0.69, Llama 1.13, Qwen3-1.7B 1.5. **Open:** this is the main quality gap between Qwen3-4B and
GPT-4o mini. A possible fix: a verification pass that searches the section for the "missing" item before
keeping the issue.

## 4. Lost context in long sections

Sections above 3,000 tokens are split into chunks on paragraph boundaries. Each chunk is reviewed, the results
are merged deterministically (quotes untouched) and one small call writes the overall summary.

- In the benchmark, `2611.38426__methods` (~3,560 tokens) was chunked for most models (2 chunks). Qwen3-4B kept
  100% valid output on it across 3 runs.
- **Long-section test** (`bench/long_section_test.py`, results in `results/long_sections/report.md`): three
  long sections (3.1K, 3.2K, 7.7K tokens), each with one flaw planted at the very end, reviewed chunked and as
  one long call.
  - *What happened:* The one long call **lost the end of the section**. It found the planted flaw in 0 of 3
    sections, and its issues quoted text from the first ~85% of the section. Example: `2611.38426__methods` whole:
    issue positions 0.1, 0.7, 0.4, 0.68 (0 = start, 1 = end), planted flaw at 1.0 missed. Chunked: found it as
    major.
  - Chunking found the planted flaw in 2 of 3 sections. It missed it in the 7.7K-token
    `2610.25295__results-and-discussion`, where the merge keeps only 6 issues from 3 chunks. Whether the last chunk
    raised it and the cap dropped it can't be told, because per-chunk outputs aren't stored. That's a logging
    gap, now noted as a next step.
  - *Why:* Small models attend less to the middle and end of a long prompt. Chunks are short enough to be read
    fully. The merge cap of 6 issues trades completeness for a readable review.
  - *Status:* **Mitigated** (chunking is the default above 3,000 tokens). Open: cross-chunk problems, and issues
    dropped by the merge cap (could rank by severity per chunk, or raise the cap for long sections).
- *Known risk of chunking:* An issue that needs two distant paragraphs (for example a number in paragraph 2 that
  contradicts paragraph 9) can't be seen by any single chunk. The merge keeps at most 6 issues, so some
  chunk-level issues are dropped.

## 5. Made-up quotes

Every quote is checked against the section text (`slm_analyzer/quotes.py`): exact, format-only difference,
elided (`...`), near-miss (fuzzy ≥ 90%), or fabricated.

**Example A, LaTeX damage (Gemma 3 4B, `2612.02805__methods`, run 0):** *"The estimator `\textbackslash
hat{\textbackslash VE}\textsubscript{a}(t)` is obtained directly from..."* The model rewrote math markup
into broken LaTeX text commands (here `\t` was even turned into a tab). The words are real, the characters are
not. This is the most common cause of non-exact quotes for Gemma and Phi.

**Example B, edited numbers (Gemma 3 4B, `2611.38426__results`, run 0):** *"...dropping from about 67% on Day 1
to roughly 38 % by Day 30..."* The sentence exists, but the model changed the wording and numbers. 83% fuzzy
match, so classed as fabricated.

**Example C, not a quote at all (Phi-4-mini, `2611.35548__results`):** *"The section does not mention the
sample size or the statistical significance of the results."* The model put its own comment in the quote field.

**Example D, title as quote (Qwen3-4B, `2611.35548__methods`, run 1):** *"MouseSeg: Open Source 3D Mouse Organ
and Tumor CT Segmentation in Under 10 Seconds Without GPUs"*. That is the paper title from the prompt, not text
from the section. Llama 3.2 3B made the same mistake.

**Example E, spliced sentence (Qwen3-4B, `2611.38426__methods`, run 2):** *"The model combines an environmental
channel (β_env) and a contact channel (β_contact)."* A paraphrase that joins two clauses. 88% match: close but
not exact, so correctly *not* repaired.

- *How it is handled:* Every quote is classified, and the result reports quote accuracy, so a fabricated quote
  is never hidden. Near-misses (≥ 90% match) are snapped to the real text and the model's original is kept in
  `quote_original`. Fabricated quotes stay flagged. An optional fallback can send a section to a stronger model
  when quote accuracy falls below a threshold.
- *Rates (raw, before repair):* fabricated Qwen3-4B 1.1%, GPT-4o mini 1.0%, Phi 5.0%, Llama 4.6%, Gemma 9.1%,
  Qwen3-1.7B 7.1%. **Mitigated:** detected every time; repair lifts Qwen3-4B to 98.2% exact.

## Other failures during the build (process, not model)

Logged in full in [EXPERIMENT_LOG.md](../EXPERIMENT_LOG.md):
- Model downloads were blocked by the network allowlist and a CDN redirect (fixed by allowing the hosts).
- A scorer bug re-checked already-repaired quotes and inflated one model's accuracy to 94% (fixed, all rescored).
- The quote checker was too strict on quote marks and trailing full stops (fixed, documented, all rescored).
- The benchmark log file was overwritten during a git merge. The raw JSONL results were not affected.
