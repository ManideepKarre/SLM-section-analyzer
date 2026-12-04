# Experiment log

This is the full step-by-step journal of the project: every decision, command, failure and change, in the
order it happened, with the reason, the alternatives considered and the lesson. It is exported from the living
project journal (a shared document kept during the work) with `scripts/export_journal.py`.

What is left out of this export: the personal timeline/contact list and interview preparation notes. Details
behind the failures and results summarised here: [docs/FAILURE_CASES.md](docs/FAILURE_CASES.md) (every failure
type with examples) and [REPORT.md](REPORT.md) (all results). Entries are numbered in the order they were written.

## 1. Project overview & requirements

The goal is to prove (or honestly disprove) that a small open language model (SLM), running offline on a normal laptop CPU, can review one research-paper section about as well as GPT-4o mini while cutting model cost by at least 80%.

**The central question (from the brief):** Can a carefully selected SLM maintain useful, reliable research-paper section reviews while reducing model cost by at least 80%, without hiding weaknesses in the results?

**Company and product:** Scivalon, product Dr. Vivian (Vivian Science). This is a 2-day internship screening task.

### What the service must do

Accept one section of a research paper and return structured feedback with five parts:

1. A concise summary
2. Strengths
3. Issues
4. Supporting quotations (exact text copied from the section, so every claim is backed by evidence)
5. Suggested improvements

### What we must build and measure

- Explore and select suitable open small language models.
- Build a working service that takes a section and returns the structured feedback above.
- Design a fair, repeatable benchmark comparing candidate SLMs with the baseline on the same papers.
- Measure five things: output quality, quotation accuracy, consistency, response time (latency) and operating cost.
- Try practical improvements: prompt refinement, handling long sections, structured output, fallback strategies.

### Constraints

| Constraint | Detail |
| --- | --- |
| Baseline to beat | OpenAI GPT-4o mini (Scivalon's current model) |
| Cost target | 80% or more cheaper than the baseline |
| Hardware | No GPU. CPU only, on a laptop |
| Connectivity | Ideally fully offline |
| Energy | Should be energy efficient |
| Data | Open-source papers and data are allowed |
| AI tools | Allowed, but every result must be validated and explained, including failures |
| Nice to have | Later comparison with the latest free OpenAI, Anthropic and Gemini models |

### Why it is hard (from the brief)

- **Evaluation quality:** a fair comparison must check whether models find the same important issues, back claims with exact quotes, and give useful feedback.
- **Small-model limits:** SLMs may return broken structured output (invalid JSON), generic comments, miss content, or lose track in long sections. We must diagnose these, not hide them.
- **Reproducibility:** the final recommendation must rest on repeatable experiments, not a few hand-picked examples.

### Deliverables checklist

- [x] Working standalone SLM section-analysis prototype (service + CLI + demo page)
- [x] Reproducible benchmark script with clear instructions (README, bench/)
- [x] Comparison report: quality, quote accuracy, consistency, latency, cost (REPORT.md, SUMMARY.md)
- [x] Documented failure cases, limitations and next steps (docs/FAILURE\_CASES.md, REPORT.md sections 7–9)
- [x] Handover package: setup instructions, Windows/Ollama demo guide, deployment guide (README)
- [x] Experiment log (EXPERIMENT\_LOG.md, exported from this journal)
- [x] Short live demo on Mani's Windows laptop: laptop run (Entry 30) and [demo video](https://youtu.be/yCeP_gcrEzU) (Entry 31)


## 3. Step-by-step log

31 steps logged from the kickoff call (Wed Dec 2) to the demo recording (Fri Dec 4). Every step has a row in the summary table (newest first) and a full entry below it. The two entries both numbered 19 are 19a and 19b, so that entries 30 and 31 (Mani's laptop result and demo link) kept their planned numbers.

### Summary (newest first)

| # | Date (Berlin) | Step | Result |
| --- | --- | --- | --- |
| 31 | Dec 4 | Recorded the demo video (unlisted on YouTube); linked from README and SUMMARY | Done; last open deliverable closed |
| 30 | Dec 4, ~11:10 | Live run on Mani's Windows laptop: Ollama + qwen3:4b-instruct-2507-q4\_K\_M | Success: about 1.5 min per section; Ollama path tested end to end |
| 29 | Dec 4, ~12:30 | Final polish: SUMMARY, GLOSSARY, chart, system diagram, default settings, how to read results | Done and pushed |
| 28 | Dec 4, ~02:00 | Repeatability 25/25 (10/10 long) without cache; chemistry: Qwen quotes 71.8% vs GPT-4o mini 92.7% | Success; chemistry shows a real gap |
| 27 | Dec 3, ~23:20 | Long-section + fallback results; deployment guide; chemistry sections; GPT-4o mini chem runs | Success; Qwen chem + repeatability running |
| 26 | Dec 3, ~20:45 | Improvement round, run 0: tuning 5/8 -> 8/8 planted flaws; held-out 0/6 -> 1/6 | Partial success: does not generalise well |
| 25 | Dec 3, ~19:30 | Determinism: temperature 0 default, result cache, 25x repeatability test queued | Code pushed, tests pass; runs overnight |
| 24 | Dec 3, ~19:20 | Brief coverage: model selection doc, Windows/Ollama demo, failure cases, experiment log, fallback + long-section tests | Docs pushed; real-model tests queued |
| 23 | Dec 3, ~19:00 | Wrote the before/after comparison script (incl. derived 'v4 prompt only') | Success; waits for runs |
| 22 | Dec 3, ~18:50 | Built 6-section held-out set (after freezing v4) and queued the improvement runs | Success; runs start after 7B |
| 21 | Dec 3, ~18:45 | Goal change: improvement round. Built prompt v4 (checklists, severity rules), rule-based safety net, two-step mode | Built and unit-tested; frozen in commit 27c16e7 |
| 20 | Dec 3, ~18:30 | Blind GPT-5 mini judge on 96 reviews | Success: Qwen3 4B 4.31 vs GPT-4o mini 3.84 |
| 19b | Dec 3, ~16:30-17:30 | Second runs, no-grammar ablation, cost analysis; merged demo redesign | Success, one log file lost (data safe) |
| 19a | Dec 3, ~15:10 | Redesigned the demo web page (two columns, linked highlighted quotes, summary bar) | Success; tested with a recorded model output, not a live run; PR #1 open |
| 18 | Dec 3, ~13:35 | Ran GPT-4o mini baseline (32 calls) after Mani added credit; made quote checker fairer | Success; checker too strict, fixed for all models |
| 17 | Dec 3, ~13:15 | Tried the GPT-4o mini baseline with Mani's key | Failed: OpenAI account has no credits |
| 16 | Dec 3, ~13:05 | Pushed code to GitHub; results auto-pushed every 30 min; side-by-side viewer | Success |
| 15 | Dec 3, ~12:30 | Analysed wrong quotes: many are LaTeX/JSON-escape damage, not invented text; fixed a scoring bug | New 'format-only' quote class; bug found and fixed |
| 14 | Dec 3, ~11:30 | Work machine restarted and stopped the benchmark; resumed | Failure, recovered (resumable design) |
| 13 | Dec 3, ~10:25-10:45 | Iteration 1 result on Qwen3 4B; found cut-off outputs; fixed; restarted benchmark | Failure found and fixed (13/16 valid → fix verified on failing case) |
| 12 | Dec 3, ~09:32 | Started the full benchmark (5 SLMs, 16 sections, 2-3 runs) | Running (~6 h). Baseline blocked: no OpenAI key |
| 11 | Dec 3, ~09:30 | Fetched arXiv papers and built a frozen test set with planted flaws | Success: 16 items. 1 of 6 papers unusable |
| 10 | Dec 3, ~09:27 | Built the analyzer core and ran a first test | Success: 6/6 exact quotes, 102 s |
| 9 | Dec 3, ~09:22 | Chose 6 candidate models and downloaded them | Success after a network fix |
| 8 | Dec 3, ~09:20 | Built llama.cpp and measured CPU speed | Success: ~50 tok/s read, ~6 tok/s write |
| 7 | Dec 3, ~09:15 | Checked the build machine and network | Failed first (hosts blocked), then fixed |
| 6 | Dec 3, ~02:15 | Extracted the brief's text for this journal | Success |
| 5 | Dec 3, ~02:15 | Decided to keep this living journal | Success: journal created |
| 4 | Dec 3 | Set the full-transparency rule | Rule in force |
| 3 | Dec 3 | Vedansh confirmed papers + baseline results are coming | Waiting on delivery |
| 2 | Before Dec 3 | Read the project brief | Requirements captured in section 1 |
| 1 | Wed Dec 2 | Kickoff call with Scivalon | Task, constraints and deadline agreed |

### Full entries

Each entry answers: what, why, alternatives considered, exact commands or code, result, success or fail, lesson.

#### Entry 1. Kickoff call with Scivalon (Wed Dec 2, 2026)

- **What:** Call with the Scivalon team about the screening task.
- **Why:** To understand the task, constraints and how success is judged.
- **Result:** Learned the key facts: baseline is GPT-4o mini; target is 80%+ cost cut; no GPU, CPU-only laptop, ideally offline, energy efficient; open-source papers allowed; ideally also compare with the latest free OpenAI, Anthropic and Gemini models later; deadline Sat Dec 5 before 11:00 Berlin; feedback/interview Monday.
- **Success/fail:** Success.
- **Date:** Wed Dec 2, 2026 (confirmed by Mani on Dec 4; this was an open question until then).
- **Lesson:** Write down constraints during the call, they drive every later decision (for example, "no GPU" rules out most 7B+ models at full precision).

#### Entry 2. Read the project brief

- **What:** Read the one-page brief "SLM for Research Papers Section Analyzer".
- **Why:** It defines the deliverables and how the work will be judged.
- **Result:** Requirements copied into section 1. Key phrase to remember: "without hiding weaknesses in the results". Honest reporting of failures is part of the grade.
- **Success/fail:** Success.
- **Lesson:** The brief rewards reproducibility over a few nice examples. The benchmark needs to run on all papers, more than once, with fixed settings.

#### Entry 3. Vedansh confirmed papers and baseline results

- **What:** Vedansh (technical contact) confirmed on Dec 3 that he will send curated papers and GPT-4o mini baseline results shortly.
- **Why it matters:** The fair comparison needs the same papers the baseline was run on.
- **Result:** Not received yet at the time of writing. Update Dec 3, ~23:00 Berlin: still not received. The whole benchmark therefore uses open-access arXiv papers (5 papers for the main set, 2 new papers for the held-out set, 2 chemistry/materials papers added on request), and the GPT-4o mini baseline was run by us on the same sections with Mani's key. If Vedansh's papers and baseline outputs arrive, they plug in without code changes: bench/import\_sections.py turns plain-text sections into the benchmark format, and bench/import\_baseline.py imports recorded GPT-4o mini outputs.
- **Plan if it is late:** Start model selection and the service using open-access papers (for example from arXiv), then swap in Vedansh's papers when they arrive. This keeps Dec 3 productive.
- **Success/fail: Not received (as of Dec 3 evening); worked around with open-access papers, import path ready.**

#### Entry 4. Set the full-transparency rule

- **What:** Mani set a standing rule: every decision, command, failure and workaround is logged and explained in plain language, with the why, the alternatives, and how to explain it to an interviewer. Nothing is hidden; if something cannot be done or shown, we say so.
- **Why:** So Mani can explain every part of the work on Monday and see where to improve.
- **Success/fail:** In force for the whole project.

#### Entry 5. Decided to keep this living journal

- **What:** Created this single shared document to record every step.
- **Why:** One place for the experiment log, the plain-language explanations, failures and interview prep.
- **Alternatives considered:**
  - A Word file on the laptop: easy to submit, but hard to keep updated from several work sessions.
  - A Markdown file in the code repository: good for developers, less readable for reviewers.
  - A shared doc (chosen): updated live, shareable by link, and exports to Word, PDF or Markdown when it is time to submit.
- **Result:** This journal, with 7 sections. Its link is saved in project memory so later work sessions keep adding to it.
- **Success/fail:** Success.
- **Lesson:** Export a Word copy before submission, as a snapshot reviewers can open offline.

#### Entry 6. Extracted the brief's text

- **What:** Turned the brief PDF into plain text so the requirements could be copied exactly.
- **Command:**

```bash
pdftotext -layout "brief.pdf" -
```

- **Why this tool:** `pdftotext` (from poppler-utils) is free, offline and keeps the layout. Alternative was retyping by hand, which risks mistakes.
- **Result:** Full text extracted, 1 page.
- **Success/fail:** Success.

#### Entry 7. Checked the build machine and network (Dec 3, ~09:15)

- **What:** Checked what the cloud work machine can do: 4 CPU cores (Intel Xeon 2.3 GHz, AVX-512), 15 GB RAM, no GPU, Python 3.13.
- **Why:** The brief says CPU only. A 4-core, 16 GB machine is close to a normal laptop, so its speed numbers are a fair stand-in.
- **Problem:** The network blocked Hugging Face (model downloads) and arXiv (papers). Only PyPI and GitHub were open.
- **Fix:** Mani approved adding the hosts huggingface.co, arxiv.org, export.arxiv.org and api.openai.com. Downloads still hung at 0 bytes. Tracing the redirect showed Hugging Face sends files from a CDN host (us.aws.cdn.hf.co), which needed a second approval.
- **Commands:** `curl -sIL https://huggingface.co/.../Qwen3-4B-Instruct-2507-Q4_K_M.gguf` (showed the 302 redirect to the blocked CDN host).
- **Alternatives considered:** Run everything on Mani's laptop via Ollama (kept as the demo path, but slower to iterate on); mirror sites (also blocked).
- **Success/fail:** Failed twice, then success.
- **Lesson:** When a download hangs with 0 bytes, follow the redirect chain. The real file often lives on a different host.

#### Entry 8. Built llama.cpp and measured CPU speed (Dec 3, ~09:20)

- **What:** Installed llama-cpp-python 0.3.38, compiled from source with CPU optimisations (`CMAKE_ARGS="-DGGML_NATIVE=ON" pip install llama-cpp-python`).
- **Why:** llama.cpp is the standard engine for running quantized models on a CPU. It runs fully offline and is also what Ollama uses under the hood.
- **Alternatives considered:** Hugging Face transformers + PyTorch (needs about 4x more RAM at full precision and is much slower on CPU); Ollama (same engine, easier on a laptop, supported as a second backend).
- **Result:** Qwen3 4B reads input at about 50 tokens/s and writes about 6 tokens/s with the JSON grammar on. One section review takes about 100 s.
- **Success/fail:** Success.
- **Lesson:** Writing (generation) dominates the time, so a shorter output format directly cuts latency and cost.

#### Entry 9. Chose six candidate models (Dec 3, ~09:22)

- **What:** Downloaded six open models, all in 4-bit Q4\_K\_M GGUF format (1.1 to 4.7 GB each).
- **Why each:** Qwen3 4B Instruct 2507 (strongest small model for following instructions and JSON); Phi-4 mini 3.8B (trained on reasoning and academic-style text); Gemma 3 4B (a third model family, for diversity); Llama 3.2 3B (the most widely used small baseline); Qwen3 1.7B (tests how small we can go, for the cost argument); Qwen2.5 7B (upper bound of what fits on a 16 GB laptop).
- **Alternatives considered:** 8B+ models (too slow on 4 cores: over 3 minutes per section); 1B models (likely too weak for scientific critique); unquantized models (4x more memory, no quality gain worth it on CPU).
- **Success/fail:** Success.
- **Lesson:** Pick models that span sizes and families, so the result says something general and not just about one model.

#### Entry 10. Built the analyzer core (Dec 3, ~09:27)

- **What:** A Python package `slm_analyzer` with: a fixed JSON output schema (summary, strengths with quotes, issues with severity, quote and fix, overall improvements); constrained decoding (the model is forced to produce valid JSON); a quote checker that marks each quote exact, near-miss or fabricated; long-section handling (split into ~3,000-token chunks, review each, merge); and fallbacks (retry with the grammar, then optionally escalate to GPT-4o mini). Also an HTTP service with a demo web page, and a command-line tool.
- **Why:** The brief names exactly these risks: invalid JSON, generic comments, wrong quotes, long sections. Each one has a measured counter-measure.
- **Alternatives considered:** Letting the model write free JSON and fixing it afterwards (kept as an ablation to show the difference); judging quotes by fuzzy match only (rejected: too lenient, a changed word changes meaning).
- **Result:** First test on a made-up methods section with obvious flaws: it flagged the overclaim and the test-set tuning as major issues; 6 of 6 quotes exact; 102 s; 544 input + 590 output tokens.
- **Success/fail:** Success.
- **Lesson:** A quote checker must normalise curly quotes, dashes and line-break hyphens, or correct quotes get marked wrong.

#### Entry 11. Built the test set (Dec 3, ~09:30)

- **What:** Downloaded 6 recent open-access arXiv papers (HTML versions) across NLP, biology, statistics, medical physics, economics and AI-and-society, and split them into sections. Picked 12 sections from 4 papers. Then made 4 extra copies with 2 planted flaws each, such as "hyperparameters were selected on the test set" or an overclaim.
- **Why:** Planted flaws give an objective quality score that does not need a baseline: we know which sentence is wrong, so we can check whether each model catches it.
- **Problem:** The economics paper gave 0 usable sections (its HTML uses a different structure). It was left out rather than hand-fixed.
- **Alternatives considered:** PDF text extraction (messy columns and hyphens); waiting for Scivalon's papers (would lose a day; they can be added with the same scripts).
- **Success/fail:** Success, with one paper dropped.
- **Lesson:** Freeze the test set in a file before running any model, so nobody can pick favourable examples afterwards.

#### Entry 12. Started the benchmark (Dec 3, ~09:32)

- **What:** Started `scripts/run_full_benchmark.sh`: 5 SLMs x 16 items x 2 runs, plus a third run and a no-grammar run for Qwen3 4B, plus Qwen2.5 7B once. Temperature 0.2 and a different seed per run, so consistency is measured honestly.
- **Why:** Consistency needs repeated runs. Every raw output is saved, including failures.
- **Blocked:** The GPT-4o mini baseline needs an OpenAI API key, which we don't have here. Asked Mani. No baseline numbers will be invented.
- **Success/fail:** Running.
- **Lesson:** Order the runs so a full first pass of every model finishes early. If time runs out, there is still a complete comparison.

#### Entry 13. Iteration 1 found cut-off outputs; fixed with grammar limits (Dec 3, ~10:25-10:45)

- **What:** The first full pass of Qwen3 4B over all 16 items finished. 13 of 16 outputs were valid. Of their 83 quotes, 96.4% were exact, 2.4% near-misses and 0% fabricated. It caught 5 of 6 planted flaws, all rated major. Mean time was 192 s per section, with ~1,560 input and ~925 output tokens.
- **Failure:** 3 of 16 outputs were invalid JSON, even with grammar-constrained decoding. All 3 hit the 1,200-token output limit mid-answer (`finish_reason = length`). The model had copied whole paragraphs (500+ characters) as "quotes", so the answer ran out of room before the JSON closed.
- **Why this matters:** The grammar only guarantees that the format is valid while the model is writing. If generation is cut off, the JSON is still incomplete. This is a classic small-model failure the brief asks us to diagnose.
- **Fix (prompt and pipeline v3):** (1) Hard limits written into the grammar: quotes at most 300 characters, at most 3 strengths, 5 issues and 4 improvements. A cut quote is still an exact prefix of the source, so it still passes the quote check. (2) The prompt now says "ONE sentence, never a whole paragraph". (3) If output is still cut off, retry once with a 50% larger token budget. (4) Token budget raised from 1,200 to 1,600.
- **Second failure on the way:** llama-cpp-python's built-in JSON-schema-to-grammar converter turned `maxLength: 300` into a 300-level nested rule that failed to load. Workaround: wrote the grammar by hand in GBNF, using its `{1,300}` repetition syntax.
- **Result:** On the section that failed before, it now returns a valid review with 9 of 9 exact quotes (286 s).
- **Fairness:** Iteration 1 outputs are archived in `results/iterations/v2/` and not mixed into the final results. The whole benchmark was restarted with v3, so every model is tested on identical settings.
- **Alternatives considered:** Just raising the token limit (simpler, but longer outputs mean slower and costlier runs, and it doesn't stop paragraph-long quotes); repairing truncated JSON (unsafe: it would silently drop half an issue).
- **Success/fail:** Failure found, fix verified on the failing case. Full re-run started ~10:45.
- **Lesson:** Constrained decoding prevents malformed JSON, but not unfinished JSON. Limit output length inside the format itself.

#### Entry 14. Machine restart stopped the benchmark (Dec 3, ~11:30)

- **What happened:** The cloud work machine restarted and killed the benchmark process after Phi-4 mini's 3rd section. Nothing was lost: every finished call is saved as one line the moment it completes, and the runner skips work already done.
- **Fix:** Restarted the same script, now fully detached (`setsid nohup scripts/run_full_benchmark.sh`), so a disconnected terminal can't stop it.
- **Communication failure:** Mani saw no progress update for about 2 hours. Lesson: post a short status at least every hour during long runs, even if it says "still running".
- **Lesson:** Design long experiments to be resumable from the start. It turned a restart into a 1-minute problem.

#### Entry 15. Wrong quotes are mostly formatting damage; fixed a scoring bug (Dec 3, ~12:30)

- **What:** Read every non-exact quote from Phi-4 mini and Gemma 3 by hand.
- **Finding:** Most are not invented. The words are right, but maths formatting broke in two ways. (1) The model wraps maths in `\( ... \)`. (2) The model writes LaTeX such as `\text` or `\frac` inside a JSON string without doubling the backslash, so the JSON reader turns `\t` into a TAB and `\f` into a form-feed (`\frac` becomes "rac"). A few really are changed, for example `\pm` rewritten as `±`.
- **Change:** The quote checker now has a separate class, **format-only**: quotes that match only after undoing those formatting changes. It is reported on its own and does NOT count as exact. This keeps the headline number strict, while showing that the problem is formatting, not hallucination.
- **Bug found in my own scorer:** The scorer re-checked quotes from the saved reviews. But the service had already auto-repaired near-miss quotes in those reviews, so the raw numbers looked better than they were (Phi-4 mini showed 94% instead of 73%). Fixed: the original model quotes are kept (`quote_original`) and scored as "raw"; repaired quotes are scored separately. Caught by comparing against the numbers printed during the run.
- **Data limitation found:** Our arXiv text keeps LaTeX source for maths (from the HTML alt-text). This makes quoting harder than plain prose and probably penalises all models in maths-heavy sections.
- **Success/fail:** Bug fixed before any results were reported.
- **Lesson:** Always cross-check a new metric against a second source. Never let a "repair" step overwrite the raw data you need to measure.

#### Entry 16. Code on GitHub, results auto-pushed (Dec 3, ~13:05)

- **What:** Mani created the private repo SLM-section-analyzer and gave the Claude GitHub app access to it, after two failed attempts (Claude cannot create repos from this session, and the app was limited to selected repos). Pushed all code. Raw outputs are now tracked in git, and `scripts/sync_results.sh` re-scores, rebuilds `results/viewer.html` (all models side by side, quotes coloured by check result) and pushes every 30 minutes.
- **Why:** Results should be visible and safe even if the cloud machine restarts again.
- **Success/fail:** Success.

#### Entry 17. GPT-4o mini baseline blocked: no API credits (Dec 3, ~13:15)

- **What:** Mani shared an OpenAI key in chat. A test call returned HTTP 429 with `credit_balance_exhausted`: "You have no credits remaining."
- **Also learned:** The code treated this 429 like a temporary rate limit and retried 4 times, wasting about 20 seconds. Changed it so a quota error fails at once with OpenAI's own message.
- **Security:** The key was used only on the command line, never written to a file or commit (checked with a search of the repo). Because it was pasted in chat, Mani was advised to revoke it after use.
- **Next:** Mani adds credit (the whole baseline costs about $0.03), or Vedansh sends recorded baseline outputs, which `bench/import_baseline.py` can score.
- **Success/fail:** Failure, waiting on Mani.
- **Lesson:** Read the error body, not just the status code. HTTP 429 can mean "slow down" or "out of money", and only the first one is worth retrying.

#### Entry 18. Baseline run; quote checker was too strict (Dec 3, ~13:35)

- **What:** After Mani added credit, ran `python bench/run_bench.py --models gpt-4o-mini --runs 2` with the key passed only as an environment variable on the command line. 32 of 32 calls valid, ~7.6 s each, about $0.019 total ($0.00059 per section).
- **Fairness note:** GPT-4o mini got the same prompt and the same JSON schema in OpenAI's strict mode. It did not get the length limits, because OpenAI's strict mode rejects them.
- **Problem found:** The first scoring showed GPT-4o mini with only 67% exact quotes and 30% near-misses. Reading them showed they were basically correct: the model swapped `"` for `'` (to avoid escaping inside JSON), added a full stop at the end of a sentence, or rendered `\times` as `×`. My checker was too strict.
- **Fix:** Single and double quote marks are treated alike, and a final full stop is ignored. Maths symbol rendering counts as format-only (still not exact). Re-scored every model with the same rules. GPT-4o mini went to 94.7% exact, Qwen3 4B to 96.9%.
- **Result so far (first pass):** Quotes exact: Qwen3 4B 96.9%, GPT-4o mini 94.7%, Llama 3.2 3B 86.1%, Phi-4 mini 84.3%, Gemma 3 4B 81.4% (with 12.7% fabricated). Planted flaws caught: GPT-4o mini 75%, Gemma 75%, Qwen3 4B 62.5%, Phi 62.5%, Llama 50%.
- **Cost finding:** On a 4-core CPU, Qwen3 4B costs about $0.0008 per section in laptop electricity and $0.0069 on a rented server, against $0.00059 for GPT-4o mini. On CPU the small model is not cheaper, so the 80% target is not met in this setup.
- **Lesson:** A strict metric needs to be checked on a strong model too. If the strongest model fails a check, suspect the check before the model.

#### Entry 19a. Demo page redesign (Dec 3, ~15:10 Berlin)

- **What:** Rebuilt the demo page that the service shows at `/`. Left column: the section text, with every quote the model gave highlighted (red = major issue, amber = minor issue, green = strength) and numbered. Right column: a summary bar (issues, major, minor, quotes verified), the summary, issues sorted major-first, strengths, suggested improvements and run details. Clicking an issue scrolls the text to its quote and flashes it; clicking a highlight jumps to the issue. Header: "SLM Section Analyzer", by Manideep Karre.
- **Why:** The old page was a plain form with a text dump. Reviewers judge a demo in seconds; linking each claim to its sentence also shows the main selling point (quotes are checked, not invented) visually.
- **How:** Moved the page out of `service.py` into one static file, `slm_analyzer/static/demo.html`. Plain HTML, CSS and JavaScript, no framework, no fonts or scripts from the internet, so it works offline. The page finds each quote in the text with a whitespace- and quote-mark-tolerant search, and handles quotes shortened with "...".
- **Alternatives considered:** React or a UI kit (rejected: Mani asked for no new frameworks, and it would need a build step); Google Fonts (rejected: breaks the offline goal, so system fonts are used).
- **Honesty:** Quotes the checker could not verify are labelled "close match" or "not found in the text" on the card, and the "quotes verified" number turns red when not all pass. They are never hidden.
- **Testing (and its limit):** Ran the real service with uvicorn and drove the page with a headless browser at desktop and phone width. The `/analyze` answer was a **recorded** Qwen3 4B output from `results/raw` (MouseSeg Methods, run 2), not a live model run, because one run takes 1-3 minutes on CPU. That record has one invented quote (the paper title), which correctly shows as "not found". Result: 5 highlights, 6 cards, 4 issues (2 major, 2 minor), 5/6 quotes verified, no browser errors, no sideways scrolling on a phone. Unit tests: 9 passed.
- **Problem found while testing:** On a phone, the "Edit text" button wrapped onto two lines. Fixed with no-wrap.
- **Result:** Pull request #1 on a branch (not pushed straight to main, so Mani can look first): https://github.com/ManideepKarre/SLM-section-analyzer/pull/1 . Benchmark code and results/ were not touched.
- **Lesson / how to explain it:** "The UI is one static file served by FastAPI. Each quote is linked both ways to its sentence, so a reader can check any claim in one click."

#### Entry 19b. Second runs, ablation, cost analysis (Dec 3, ~16:30-17:30)

- **Consistency (2 runs each, issue overlap F1, 1 = same issues):** Qwen3 4B 0.68, GPT-4o mini 0.45, Phi-4 mini 0.37, Gemma 3 4B 0.37 (partial). The baseline is less consistent than the best small model.
- **No-grammar ablation (Qwen3 4B, prompt only):** 2 of the first 8 outputs were invalid JSON on the first try, and the output was 34% longer (1,138 vs 849 tokens). The grammar matters for reliability.
- **Cost analysis (`bench/cost_analysis.py`):** An 80% cut means at most $0.000117 per section. On a laptop that already exists (electricity only), a review must take at most 26 s. On a rented 4-vCPU server, at most 3.1 s. Our CPU models take 86-192 s.
- **Merge:** Another thread redesigned the demo page and merged it to GitHub. Merged it into local work and kept the newer benchmark results.
- **Small failure:** During that merge, a `git checkout` of `results/bench_log.txt` replaced the file the running benchmark was writing to, so the rest of that log went to a deleted file. No results were lost: every result is saved separately in `results/raw/*.jsonl`. Lesson: never touch files a running process writes to.

#### Entry 20. Blind AI-judge quality scores (Dec 3, ~18:30)

- **What:** Mani approved it. `bench/judge.py` sent GPT-5 mini each section plus one review, with the model name hidden and in random order. It scored correctness, specificity, usefulness and coverage from 1 to 5, and counted invalid issues. 96 judgements, about $0.26.
- **Result (mean of 4 dimensions):** Qwen3 4B 4.31, Gemma 3 4B 4.17, GPT-4o mini 3.84, Phi-4 mini 3.58, Llama 3.2 3B 3.05, Qwen3 1.7B 2.77.
- **Nuance:** GPT-4o mini scores highest on correctness (4.69) and has the fewest invalid issues per review (0.25 vs 0.69 for Qwen3 4B). Qwen wins on specificity (4.81 vs 3.94) and coverage (3.31 vs 2.69), partly because it raises more issues.
- **Known biases:** The judge is an OpenAI model, like the baseline (possible self-preference, which would favour GPT-4o mini, not Qwen). It may also prefer longer reviews. There is only 1 judge and 16 items per model. This is one signal, not ground truth; a human check of a few disagreements is the recommended next step.
- **Lesson:** Report the sub-scores, not just the average. The average hides that the baseline makes fewer mistakes.

#### Entry 21. Goal change: make the analyzer miss fewer issues (Dec 3, ~18:45)

- **Why:** Mani asked for an improvement round on Qwen3 4B (no fine-tuning, CPU only), not just a comparison.
- **Prompt v4:** The original rules, plus a checklist chosen by section type (methods: process temperature/time, amounts/ratios, sample size, controls, statistics, data splits; results: uncertainty, number of runs, overclaiming, consistency; discussion: causal language, limitations, practical claims; introduction: gap, prior work, overstated contributions). Plus Mani's severity rules: missing information needed to reproduce = major; overclaiming = major; leakage/data removal = major.
- **Rule-based safety net (`slm_analyzer/rules.py`):** Regular-expression checks that run next to the model: overclaiming words (proves, conclusively, clearly demonstrates, ready for commercial use, superior to all), causal claims next to correlation words, single run/seed, tuning on the test set, data removed because it didn't fit, process steps (annealed, dried, calcined...) missing a temperature or time, and results numbers without uncertainty. Each finding quotes the exact sentence. **Merging:** if the model already raised that sentence, the rule only upgrades its severity to major; otherwise the finding is added, marked as coming from a rule. Caps per rule limit noise.
- **Two-step mode (optional):** First the model lists which checklist items are missing, then it writes the review with that list as a hint. It costs one extra call.
- **Tuning on the tuning set:** Running the rules over the 16 existing sections showed two false alarms ("cured" meaning a patient was cured, in a simulation paper), so ambiguous verbs were removed. Data exclusion was missed when the sentence order was reversed, so a second pattern was added.
- **Honest limitation (stated up front):** The rule wording ("conclusively prove", "single run") matches the planted flaws in the tuning set, so tuning-set recall will be inflated by construction. Only the held-out set counts.
- **Frozen:** commit 27c16e7, before any held-out data existed.

#### Entry 22. Held-out set and queued runs (Dec 3, ~18:50)

- **Held-out set (`data/benchmark/heldout_v1.jsonl`):** 6 sections from 2 papers never used before: a crystal-growth materials paper (arXiv 2611.35482) and a protein-ligand co-folding paper (arXiv 2611.27058). That is 3 natural sections plus 3 with 6 new planted flaws: two **deletions** (the crystal growth rate and the cooling rate removed from the methods) and four insertions with new wording ("can be used in drug discovery without any further experimental validation", "highly significant" with no test, systems "left out" when models disagreed, a cutoff fixed on the evaluation systems).
- **Promise kept:** After this set exists, nothing in the analyzer changes except logged bug fixes. One example: the held-out methods write °C in LaTeX (`^{\circ}\mathrm{C}`), which the temperature rule doesn't recognise. I noticed it while building the set, but I did NOT fix it, so the held-out result stays honest. It goes into the failure list instead.
- **Queued (`scripts/run_improvement_round.sh`):** v4 + rules on the 16 tuning sections; current vs improved on the 6 held-out sections, 2 runs each; two-step on held-out (untuned, reported as such). It starts only when the 7B run ends, so latency numbers stay clean.
- **Lesson:** Freeze the method before building the test set, and write the test flaws without checking them against the method.

#### Entry 23. Before/after comparison script (Dec 3, ~19:00 Berlin)

- **What:** `bench/compare_improvement.py` writes `results/improve/comparison.md`. For each variant it reports planted flaws found, found as major, exact quotes (model's own quotes before repair; rule quotes excluded because they are exact by construction), issues per review, rule-added issues per review and seconds per section.
- **Variants:** v3 original prompt; v4 prompt + rules; v4 + rules + two-step (held-out only); and a *derived* "v4 prompt only" that removes rule-added issues and undoes rule severity upgrades from the v4+rules runs.
- **Why the derived variant:** It separates what the better prompt did from what the regex safety net did, without spending another ~1 hour of CPU on a separate run. Limitation: it is exact for issues (rules run after the model and never change model text), so it is a fair stand-in.
- **Alternatives considered:** Extending `score.py`; rejected because the comparison needs two different item sets and the derived variant, and keeping `score.py` unchanged keeps earlier numbers reproducible.
- **Status:** Qwen2.5-7B run at 8/16 sections; improvement runs start automatically afterwards. Sanity check on existing data: v3 run 0 on the tuning set finds 5/8 planted flaws (all as major), 96.9% exact quotes, 182 s per section.
- **Interview angle:** "How do you know the rules helped and not just the prompt?" The table splits them; and the held-out set (built after freezing v4, new wording) shows whether either part generalises.

#### Entry 24. Covering every line of the brief (Dec 3, ~19:20 Berlin)

- **Why:** Mani listed 7 missing items: model selection doc, long-section test, fallback test, failure cases doc, REPORT.md, experiment log in the repo, Windows demo guide.
- **Done now:** `docs/MODEL_SELECTION.md` (six models with size, licence, context, measured speed/quality; rejected models with reasons); README "Demo" section for Windows + Ollama with no compiling and a 60 MB `requirements-demo.txt`; `docs/FAILURE_CASES.md` with real examples by section id; `EXPERIMENT_LOG.md` exported from this journal (personal timeline/contacts and interview notes left out).
- **Disk constraint:** The demo laptop has ~2 GB free. Qwen3-4B through Ollama is 2.5 GB, so the guide uses `qwen3:1.7b` (~1.4 GB) and states that it is weaker (78% exact quotes, 31% planted flaws).
- **Ollama backend fixes found while writing the guide:** it didn't pass `finish_reason`, so the truncation retry never fired on Ollama; it sent the schema with long length limits (risky for grammar conversion); added a `think: false` option for Qwen3 hybrid models. Not tested end-to-end because ollama.com is blocked on the build machine. Checked with a mocked server.
- **Fallback test:** unit tests with deliberately broken backends (prose, cut-off JSON, wrong schema, made-up quotes) all show the right chain: grammar retry, then truncation retry, then escalation. A real-model version runs tonight. Benchmark usage: grammar retry needed on 4/16 sections only in the no-grammar ablation; 0 escalations (not enabled in the benchmark).
- **Long-section test:** three sections above 3,000 tokens, each with a flaw planted at the very end, reviewed chunked vs whole. Queued after the improvement round.
- **Bug found on the way:** both new test scripts read the model registry with the wrong key. Caught by reading the code before the runs started.

#### Entry 25. Determinism and result cache (Dec 3, ~19:30 Berlin)

- **Why:** Kickoff requirement: the same section analysed 25 times must give the same output.
- **What:** Service and CLI default to temperature 0 (greedy decoding), seed 0, a fixed prompt version and one model file. In deterministic mode the llama.cpp state is reset before each call, so a previous request's reused prompt cache can't influence the next. New `slm_analyzer/cache.py`: the key is the SHA-256 of text + title + section name + model identity (name, file name, file size) + prompt version + every output-changing setting. One JSON file per key in `cache/`, written atomically. `meta.cached` shows a hit. Failed reviews are never cached.
- **Alternatives:** Cache only (rejected: it hides whether the model itself is deterministic, and the first call for any new input would still vary); caching in the HTTP layer only (rejected: the CLI should behave the same).
- **Test design:** `bench/repeatability_test.py` runs (a) cache off: 25 fresh analyses per section, and (b) cache on: 25 calls. Two normal sections get 25 uncached runs each; the long section (2 chunks, ~7 min per run) gets 10 to fit the time budget. This is stated openly.
- **Honest limit:** Determinism at temperature 0 is not the same as stability: with different seeds at temperature 0.2 the benchmark issue overlap is 0.62, so the review content depends on sampling. The report will show both.

#### Entry 26. Improvement round, first results (Dec 3, ~20:45 Berlin)

- **Tuning set (16 sections, 8 planted flaws), v3 -> v4 prompt only (derived) -> v4 + rules:** planted flaws found 5/8 -> 6/8 -> 8/8 (all major); exact quotes 96.9% -> 95.0% -> 95.0% (model quotes only); issues per review 3.75 -> 4.06 -> 4.38; time 182 s -> 198 s per section.
- **Held-out set (6 sections, 6 planted flaws, new wording):** found 0/6 -> 1/6 -> 1/6 (only "highly significant" without a test); exact quotes 67.6% -> 80.0%; time 176 s -> 212 s.
- **Interpretation:** On the tuning set, the rules catch flaws whose wording they were written for (inflated by construction, as noted when they were written). On new text, the gain is small: deleted parameters (growth and cooling rate), a vague exclusion and an evaluation-tuned cutoff were all missed. The v4 prompt makes the model raise more "missing" issues, but not the right ones (for example "melting temperature not specified" where the text says "above the melting point").
- **Checked the matcher by hand:** printed every issue for the held-out seeded sections. No missed match; the flaws really were not raised.
- **Lesson:** Rules and checklists tuned on a few examples overfit their wording. A held-out set built after freezing is what exposed it.
- **Next:** run 1 for both variants and the two-step variant (~1 h), then the long-section, fallback and repeatability tests.

#### Entry 27. Long sections, fallbacks, deployment, chemistry (Dec 3, ~22:30-23:20 Berlin)

- **Long-section test:** chunked vs one long call on 3 sections (3.1K-7.7K tokens), flaw planted at the very end. Valid output 6/6. Chunked found the flaw in 2/3, one long call in 0/3, so the long call loses the end of the section. Chunking costs 25-48% more time. Non-exact quotes are LaTeX damage (for example `\rho` written as `\ho`), not chunk borders. Logging gap found: per-chunk outputs aren't stored, so I can't tell whether the 7.7K section's flaw was dropped by the merge cap of 6 issues.
- **Fallback test (real model):** four forced failures (prose, cut-off JSON, wrong schema, made-up quotes) each triggered the right step and ended valid with 5/5 exact quotes. In real runs with the grammar on: 0 fallbacks needed.
- **Fixed an overstatement on the way:** the fallback report said the grammar makes invalid output "impossible". Corrected: a cut-off answer is still possible and has its own retry.
- **Deployment guide:** Dockerfile (Railway), CORS via `SLM_CORS_ORIGINS`, the frontend reads its backend URL from `frontend/config.js` or `?api=`, `netlify.toml`, Ollama-as-a-separate-service option (`SLM_OLLAMA_URL`). Railway prices read from docs.railway.com: $20/vCPU-month and $10/GB-month, so about $0.01 per section when busy. Not built or deployed here; the README says so.
- **Chemistry/materials:** arXiv API rate-limited (HTTP 429); used the arXiv listing pages instead. Several candidate papers had no HTML version or no section headings (letter format). Picked 2611.35418 (molecular crystal electrolyte; experimental details with synthesis conditions; CC BY-NC-ND, used unmodified) and 2611.40689 (LLM-guided electrolyte additive discovery; results + discussion; arXiv licence). Set: `data/benchmark/chem_v1.jsonl`.
- **GPT-4o mini on chemistry:** Mani supplied a new key for this run only. It was passed as an environment variable for that one command, never written to disk, and I grepped results/logs afterwards to confirm. 6/6 valid. Mani was told the key can be deleted.
- **Report changes:** own-device scenario (Scivalon cost ≈ $0 per review), held-out gain (0/12 -> 2/12) stated as much smaller than tuning gain (5/8 -> 8/8), next step: compare with the current Gemini Flash-Lite and the smallest Claude model.
- **Promise kept in code:** the fetch script mentioned a `bench/import_sections.py` that didn't exist. Wrote it (plain-text sections to benchmark format) and tested it.

#### Entry 28. Repeatability and chemistry results (Dec 4, ~02:00 Berlin)

- **Repeatability (Qwen3-4B, temperature 0, seed 0, v3):** cache off: 25/25 byte-identical reviews on two normal sections, 10/10 on the long (2-chunk) section; cache on: 25/25 on all three (24 hits each, the first call runs the model). The long section got 10 uncached runs instead of 25 to save ~1.4 h of CPU; stated in the report.
- **Why it works:** greedy decoding on the same CPU, llama.cpp build and model file is deterministic; the per-call state reset removes influence from earlier requests. The cache also guards against a different CPU or library version changing floating-point rounding.
- **Honest limit written into the report:** determinism is not stability. With different seeds (temperature 0.2) only ~62% of issues overlap, so a fixed seed shows one sample of what the model could say.
- **Chemistry (3 sections, 2 runs each):** GPT-4o mini 92.7% exact quotes, 100% after repair, 9.8 s per section; Qwen3-4B 71.8% exact, 84.6% after repair, 7.7% fabricated (one paper title used as a quote), 203 s. Cause: Qwen rewrites chemical notation (ΔE\_red(Li+)≥1.5 V, LaTeX \\mathrm forms) and trims long sentences. Qwen is more consistent between runs (0.54 vs 0.17).
- **Correction on the way:** the chemistry score table reused the main set's judge table (score.py reads all judge files). Removed it from the chemistry tables and noted that no judge was run there.
- **Lesson:** domain matters. Quote accuracy that matched GPT-4o mini on ML/statistics papers drops on chemistry notation, which is exactly Scivalon's focus.

#### Entry 29. Final polish for submission (Dec 4, ~12:30 Berlin)

- **Default prompt decision:** kept v3 (not v4 + rules) as the service default. Reasons: v3 is what the whole benchmark and the 25x repeatability test used; v4 + rules improved held-out recall only 0/12 -> 2/12, costs ~12% more time, raises more majors and its false-alarm rate is unmeasured. No re-run of the repeatability test was needed because the default didn't change. README now states the default settings in a table and why v4 + rules is opt-in.
- **README diagram:** said "prompt (v2)", a leftover from an early prompt version. Redrawn: cache check, prompt v3, chunking, grammar, retries/fallback, quote check, optional rule merge, repair, cache save.
- **The 96.9% question:** it was not an old pre-fix figure. It was v3 run 0 only (16 reviews), recomputed with the final checker, while section 3 reports all 3 runs (94.7%). To avoid two numbers for the same thing, the improvement table now shows v3 over all 3 runs (15/24 flaws, 94.7% exact), with a note that run 0 alone also found 5/8.
- **New:** SUMMARY.md (one page, plain English, 5 key numbers), docs/GLOSSARY.md (20 terms), cost-vs-quality chart (docs/img/cost\_vs\_quality.png from bench/make\_chart.py; label positions fixed after looking at the rendered image), mermaid system diagram in REPORT.md, a "How to read the results" section in the README, and links to EXPERIMENT\_LOG.md wherever the journal is mentioned.

#### Entry 30. Live run on Mani's Windows laptop (Dec 4, ~11:10 Berlin)

- **What:** Ran the service on Mani's own Windows laptop through Ollama with `qwen3:4b-instruct-2507-q4_K_M` (the recommended model, ~2.5 GB, not the 1.7B fallback), following the README demo guide.
- **Why:** The Ollama path had only been checked with a mocked server, because ollama.com is blocked on the build machine (Entry 24). The brief also asks for a live demo on a laptop.
- **Result (with numbers):** It worked. One section took about 1.5 minutes: three reviews took 90 s, 70 s and 90 s (Ollama server log). The laptop wrote about 10–11 tokens/s, roughly twice the 4.5 tokens/s of the 4-vCPU benchmark machine. These were short sections (~750–820 prompt tokens), so the time is not directly comparable with the benchmark's 191 s.
- **Success / fail:** Success. The Ollama backend is now tested end to end on a real laptop. The truncation retry was not triggered in these runs, so it is still untested on Ollama.
- **Lesson / what to improve:** The cost table still uses the benchmark machine's 191 s. Running the 16 benchmark sections on the laptop would show whether its faster CPU changes the cost picture.

#### Entry 31. Demo video recorded (Dec 4)

- **What:** Recorded a short demo of the service and uploaded it to YouTube as unlisted: [demo video](https://youtu.be/yCeP_gcrEzU).
- **Why:** The brief asks for a short live demo. A video lets reviewers see it working without installing anything.
- **Result:** Linked under a "Demo" heading in the README and in SUMMARY.md. The last open deliverable in section 1 is ticked.
- **Success / fail:** Success.

#### Template for new entries

- **What:**
- **Why:**
- **Alternatives considered:**
- **Commands / code:**
- **Result (with numbers):**
- **Success / fail:**
- **Lesson / what to improve:**


## 4. Concepts explained simply

Plain-language definitions of every term this project uses. New terms get added here as they come up.

| Term | Simple explanation |
| --- | --- |
| Language model (LLM) | A program trained on lots of text that predicts the next word. Chat assistants are built on these. |
| Small language model (SLM) | A language model small enough to run on a normal laptop, usually about 0.5 to 8 billion parameters. Cheaper and private, but usually less capable than big cloud models. |
| Parameters | The numbers inside a model that it learned during training. More parameters usually means smarter but slower and more memory-hungry. |
| Baseline | The thing we compare against. Here: Scivalon's current model, GPT-4o mini, called through OpenAI's paid API. |
| Open model / open weights | A model whose files can be downloaded and run on your own machine, for free, with no internet. |
| CPU vs GPU | A CPU is the normal processor in every laptop. A GPU is a graphics chip that runs AI much faster. We must use CPU only. |
| Quantization | Shrinking a model by storing its numbers with less precision (for example 4-bit instead of 16-bit). It uses about 4x less memory and runs faster on CPU, with a small loss in quality. |
| GGUF | A file format for quantized models, used by llama.cpp and Ollama to run models on CPU. |
| Inference | Running a trained model to get an answer (as opposed to training it). |
| Token | A piece of a word that models read and write. Roughly 1 token is about 3/4 of an English word. Cloud APIs charge per token. |
| Context window | How much text (in tokens) a model can read at once. A long paper section may not fit in a small model's window. |
| Chunking | Splitting a long section into smaller pieces the model can handle, then combining the results. |
| Prompt | The instructions and text we send to the model. |
| Prompt engineering | Improving the wording of the prompt to get better answers. |
| Structured output / JSON | Making the model answer in a fixed machine-readable format (fields like summary, strengths, issues). Small models sometimes break the format. |
| Schema validation | Automatically checking the model's JSON has all required fields of the right type. |
| Constrained decoding (grammar) | Forcing the model, while it writes, to only produce text that matches the JSON format. Prevents broken output. |
| Fallback | A backup plan when the model fails, for example retry, use a simpler prompt, or switch to another model. |
| Quote accuracy | Whether the "supporting quotes" the model gives really appear word for word in the original section. Made-up quotes are a serious failure. |
| Hallucination | When a model states something confidently that is not true or not in the source text. |
| Consistency | Whether the model gives similar answers when run several times on the same input. |
| Temperature | A setting for randomness. 0 means the same answer every time (most consistent); higher means more varied. |
| Latency | How long one request takes, in seconds. |
| Throughput | How many requests or tokens per second the system can handle. |
| Cost per review | What one section review costs. For the API: tokens times price. For local: electricity plus hardware share, close to zero per request. |
| LLM-as-a-judge | Using a strong model to score another model's answers against a rubric. Fast, but has its own biases, so we should also check some by hand. |
| Benchmark | A fixed, repeatable test: same papers, same settings, same scoring, so results can be compared fairly. |
| Reproducibility | Anyone can rerun the benchmark and get the same (or very close) numbers. |
| llama.cpp | Free, open-source program that runs GGUF models on a normal CPU. Ollama and LM Studio use it inside. We call it from Python (llama-cpp-python). |
| Q4\_K\_M | The name of a common 4-bit quantization level. It is a good balance: about 4x smaller than the original model with only a small quality loss. |
| Reading vs writing speed | A model reads the input fast (all words at once, ~50 tokens/s here) but writes its answer one token at a time (~6 tokens/s here). So the length of the answer drives the time. |
| Planted (seeded) flaw | A wrong sentence we add on purpose to a real section, such as "we tuned on the test set". Because we know it is there, we can measure whether a model catches it, without needing a baseline. |
| Near-miss quote / quote repair | A quote where the model changed a word or two. We count it as wrong, but we can repair it by replacing it with the real sentence from the text. We report both numbers. |
| Random seed | A number that fixes the model's randomness. Same seed and same settings give the same answer. We use a different seed per run to test consistency honestly. |
| Ablation | Turning one feature off to see how much it matters. Example: running without the JSON grammar to see how often the format breaks. |
| Frozen test set | The exact list of test sections, saved in a file before any model runs, so nobody can pick favourable examples afterwards. |
| Marginal vs full cost | Marginal cost is the extra cost of one more review on hardware you already have (just electricity). Full cost includes paying for the machine itself, such as renting a server per hour. |
| Issue overlap F1 | A score from 0 to 1 for how many issues two reviews have in common. 1 means the same issues, 0 means none shared. Used for consistency and for agreement with the baseline. |


## 5. Failures & improvements

22 real failures were logged between Dec 3 and Dec 4. 12 are fixed, 4 were worked around or partly fixed, and 6 are still open. The most important open ones are about quality: wrong "missing" claims, missed quiet method flaws, chemistry notation in quotes, and a small gain on new text. Each row points to its full journal entry.

### Real failures log (newest first)

| Date (Berlin) | What failed | Why (root cause) | What we did | Fixed? | Lesson |
| --- | --- | --- | --- | --- | --- |
| Dec 4, ~02:00 (E28) | The chemistry results table showed judge scores, but no judge was run on chemistry | score.py reads every judge file, so it reused the main set's judge table | Removed the judge table from the chemistry results and noted that no judge was run there | Yes | Check where every number in a table comes from |
| Dec 4, ~02:00 (E28) | Qwen3-4B quotes on chemistry: only 71.8% exact (GPT-4o mini: 92.7%), 7.7% fabricated | The model rewrites chemical notation (ΔE\_red(Li+)≥1.5 V, LaTeX \\mathrm forms), trims long sentences, once used the paper title as a quote | Every bad quote was caught by the checker and reported. Proposed fix: normalise notation before comparing, add chemistry text to fine-tuning | Open | Test on the target domain early: Scivalon's focus is chemistry |
| Dec 3, ~22:30 (E27) | Can't tell if the 7.7K-token section's end flaw was lost in the merge | Per-chunk outputs were not stored | Written down as a logging gap | Open | Store intermediate outputs, not just the final answer |
| Dec 3, ~22:30 (E27) | The fallback report said invalid output was "impossible" with the grammar | Overstatement: a cut-off answer is still possible | Corrected the wording; the cut-off case has its own retry | Yes | Say exactly what a safeguard guarantees |
| Dec 3, ~20:45 (E26) | Improvement round: small gain on new text. Held-out 0/12 → 2/12, while the tuning set went 5/8 → 8/8 | The rules and checklist fit the wording of the tuning flaws (overfitting). New wording and deleted values were missed | Reported both numbers; the held-out one is the one to quote. v4 + rules stays opt-in, v3 stays the default | Open | Freeze the method before building the test set; trust held-out numbers |
| Dec 3, ~19:20 (E24) | Ollama backend: the truncation retry never fired | It did not pass finish\_reason; it also sent risky schema length limits | Fixed both and added think: false for Qwen3. Checked with a mocked server only, because ollama.com is blocked on the build machine | Partly: backend tested end to end on Mani's laptop (E30); the truncation retry itself not yet triggered there | Test every backend path, not just the main one |
| Dec 3, ~19:20 (E24) | The new long-section and fallback scripts read the model registry with the wrong key | Coding slip | Caught by reading the code before the runs | Yes | Read new scripts before long runs start |
| Dec 3, ~18:50 (E22) | The temperature rule doesn't recognise °C written in LaTeX (^{\\circ}\\mathrm{C}) | Rule written for plain text | Deliberately not fixed, so the held-out result stays honest | Open | Note a problem rather than quietly fixing it on test data |
| Dec 3, ~16:30 (E19b) | The rest of results/bench\_log.txt went to a deleted file | A git checkout during a merge replaced the log file the running benchmark was writing to | No results lost: every result is saved separately in results/raw | Yes (no data lost) | Never touch files a running process writes to |
| Dec 3, ~13:35 (E18) | Quote checker too strict: GPT-4o mini showed only 67% exact quotes | It treated ' vs ", a final full stop and × vs \\times as wrong | Quote marks treated alike, final full stop ignored, maths rendering counted as format-only (not exact); re-scored every model | Yes | If the strongest model fails a check, suspect the check first |
| Dec 3, ~13:15 (E17) | GPT-4o mini baseline blocked: HTTP 429 "no credits". The code retried 4 times | OpenAI account had no credit; the code treated a quota error like a rate limit | Mani added credit; quota errors now fail at once with OpenAI's message | Yes | Read the error body, not just the status code |
| Dec 3, ~12:30 (E15) | Scorer bug: Phi-4 mini showed 94% exact quotes instead of 73% | The scorer re-checked quotes the service had already auto-repaired | Original quotes kept (quote\_original) and scored as raw; repaired quotes scored separately | Yes | Never let a repair step overwrite the raw data you measure |
| Dec 3, ~12:30 (E15) | Many "wrong" quotes were LaTeX/JSON escape damage (\\frac became "rac") | Models write LaTeX inside JSON without doubling backslashes | New "format-only" quote class, reported separately and not counted as exact | Mitigated | Look at failures by hand before counting them |
| Dec 3, ~11:30 (E14) | The machine restarted and killed the benchmark; Mani saw no update for ~2 hours | Cloud machine restart; no status messages during the long run | Resumed from saved results (resumable design), detached the process; hourly status from then on | Yes | Make long runs resumable and report progress at least hourly |
| Dec 3, ~10:25 (E13) | 3 of 16 Qwen3-4B outputs were cut-off, invalid JSON | Paragraph-long "quotes" used up the 1,200-token limit before the JSON closed | Length limits inside the grammar, "one sentence" rule in the prompt, retry with 1.5x budget, budget 1,600; full benchmark restarted | Yes: 0 of 208 local calls invalid afterwards | Constrained decoding stops malformed JSON, not unfinished JSON |
| Dec 3, ~10:25 (E13) | The built-in schema-to-grammar converter failed on maxLength 300 | It produced a 300-level nested rule | Wrote the grammar by hand in GBNF | Yes | Know the tool's limits; have a manual path |
| Dec 3 (E7, E9) | Model downloads and arXiv blocked on the build machine | Network allowlist; Hugging Face also redirects to a separate CDN host | Mani approved the hosts (2 rounds) | Yes | Follow redirects when a download hangs at 0 bytes |
| Dec 3 (E11) | Economics paper gave 0 usable sections | Its arXiv HTML uses a different heading structure | Left it out of the test set | No (not needed) | Section splitting is a weak point for arbitrary papers |
| Dec 3 (E12, E17, E18) | Couldn't run the GPT-4o mini baseline | No OpenAI key at first, then no credit | Mani supplied a key and added credit; 32/32 baseline calls ran at ~13:35 | **Yes (fixed Dec 3, ~13:35)** | Never fill a missing baseline with guesses |
| Benchmark finding (E20) | Qwen3-4B raises more wrong issues: 0.69 per review vs 0.25 for GPT-4o mini | Mostly "X is missing" when the section does say X | Reported as the main quality gap. Proposed fix: a check that searches the section before keeping a "missing" issue | Open | Report sub-scores, not only the average |
| Benchmark finding (E26) | Quiet method flaws (single run, tuned on the test set, deleted values) mostly missed | Hard for every model, GPT-4o mini included; prompting and rules don't generalise | Reported; next step is fine-tuning or a stronger model | Open | Planted flaws show what a model can't see |
| Vedansh's papers (E3) | Curated papers and baseline results never arrived | Outside our control | Used open-access arXiv papers and ran the baseline ourselves; import scripts ready for his data | Worked around | Don't let a missing input block the plan |

### Risks we expected on Dec 3, and what actually happened

| Risk | Plan | What actually happened |
| --- | --- | --- |
| Broken JSON output | Schema validation, constrained decoding, retry | Happened (3/16 cut off in iteration 1). Fixed: 100% valid for every model, 0 fallbacks needed with the grammar on |
| Made-up quotes | Check every quote word for word | Rare on the main set (Qwen3-4B 1.1% fabricated, GPT-4o mini 1.0%), worse on chemistry (7.7%). Every one was caught |
| Generic comments | Prompt asks for specific issues; judge penalises generic ones | Not a problem for Qwen3-4B (judge specificity 4.81/5). More common for Phi-4 mini and Llama 3.2 3B |
| Lost context on long sections | Chunk and merge | One long call missed a flaw at the end 3/3 times; chunking found it 2/3 times. Problems spanning two chunks remain invisible |
| Too slow on CPU | 4-bit models, measure time | Happened: 191 s per section for Qwen3-4B. This is the main reason the cost target is not met |
| Baseline data arrives late | Start with open-access papers | Happened: never arrived. We ran the baseline ourselves |
| Unfair comparison | Same prompt, papers, settings | Kept, with one stated difference: GPT-4o mini didn't get the length limits, because OpenAI's strict mode rejects them |
| Tight time (2 days) | Smallest working version first | All deliverables done on Fri Dec 4, including the live laptop run (E30) and the demo video (E31) |
| Deadline vs working hours | Treat Friday night as the finish line | On track |

### Where we can improve

**How we work:**

- Make every long run resumable and post a status at least hourly.
- Freeze the method before building a test set, and quote held-out numbers, never tuning-set numbers.
- Cross-check every new metric against a second source, and on the strongest model first.
- Never let a repair or clean-up step overwrite raw data; store intermediate outputs (per-chunk reviews).
- Never touch files a running process is writing to.
- Test on the customer's domain (chemistry) from the start, not at the end.

**The product (next steps from REPORT.md section 9):**

- Speed first: batching, shorter output, speculative decoding or a cheap GPU. Cost is the blocker.
- A "missing" check: search the section before keeping a "X is missing" issue.
- Normalise chemical notation (sub/superscripts, Unicode vs LaTeX) before checking quotes.
- Fine-tune Qwen3-4B with LoRA on a GPU, targeting wrong "missing" claims, quiet method flaws and chemistry text.
- A cascade: send a section to GPT-4o mini only when the checks fail.


## 6. Results

**Quality is close to GPT-4o mini; the 80% cost cut is not reached on a CPU.** Qwen3-4B matches GPT-4o mini on quotes (94.7% exact), is more consistent and scores higher with the blind judge, but raises more wrong issues and finds fewer planted flaws. No local model gets near the 80% target of $0.117 per 1,000 sections. If the model runs on the user's own device, Scivalon's own cost is about $0 per review.

### Main benchmark (16 sections, from results/summary.json)

| Model | Runs / calls | Valid JSON | Exact quotes, raw → after repair | Planted flaws found | Issue overlap between runs (F1) | Judge mean 1–5 (invalid issues per review) | s per section | $ per 1k sections, laptop electricity | $ per 1k sections, rented server |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| GPT-4o mini (baseline) | 2 / 32 | 100% | 94.7 → 97.6% | 75.0% | 0.45 | 3.84 (0.25) | 7.6 | $0.586 (API) | n/a |
| **Qwen3-4B (service default)** | 3 / 48 | 100% | 94.7 → 98.2% | 62.5% | 0.62 | 4.31 (0.69) | 191 | $0.854 | $7.27 |
| Gemma 3 4B | 2 / 32 | 100% | 84.8 → 89.1% | 75.0% | 0.44 | 4.17 (0.44) | 189 | $0.843 | $7.18 |
| Qwen2.5-7B | 1 / 16 | 100% | 88.1 → 94.0% | 50.0% | n/a (1 run) | not judged | 131 | $0.585 | $4.98 |
| Phi-4-mini | 2 / 32 | 100% | 83.6 → 92.1% | 56.2% | 0.37 | 3.58 (0.38) | 107 | $0.480 | $4.09 |
| Llama 3.2 3B | 2 / 32 | 100% | 84.8 → 92.7% | 37.5% | 0.35 | 3.05 (1.13) | 108 | $0.481 | $4.10 |
| Qwen3-1.7B | 2 / 32 | 100% | 78.1 → 89.0% | 31.2% | 0.41 | 2.77 (1.50) | 83 | $0.371 | $3.16 |

### Cost to Scivalon, three ways (Qwen3-4B, per 1,000 sections)

| Scenario | Cost | vs GPT-4o mini ($0.586) |
| --- | --- | --- |
| Runs on the user's own device: Scivalon's cost | ≈ $0 | about −100% for Scivalon (the user pays ~$0.85 of electricity and waits ~3 minutes) |
| Laptop already owned: electricity only | $0.854 | +46% |
| Rented 4-vCPU server (Hetzner CCX23), fully busy | $7.27 | about 12x more |

To reach −80% on a laptop a review would need to take at most 26 s; on the server at most 3.1 s.

### Other final results

- **Improvement round:** held-out set 0/12 → 2/12 planted flaws found; tuning set 5/8 → 8/8 on the same seed. The held-out gain is much smaller and is the one to quote.
- **Repeatability:** 25/25 identical reviews on both normal sections and 10/10 on the long section without the cache; 25/25 on all three with the cache.
- **Long sections:** a flaw planted at the end was found 2/3 times with chunking vs 0/3 in one long call.
- **Fallback:** 4/4 forced failures recovered; 0 fallbacks needed in real runs with the grammar on.
- **Chemistry/materials (3 sections):** exact quotes 71.8% for Qwen3-4B vs 92.7% for GPT-4o mini.
- **Windows laptop (Ollama, Qwen3-4B-Instruct-2507 Q4\_K\_M):** works end to end; about 1.5 minutes per short section (3 reviews), writing ~10–11 tokens/s vs 4.5 on the benchmark machine. Not run on the 16 benchmark sections, so the cost table above still uses 191 s. [Demo video](https://youtu.be/yCeP_gcrEzU).

How each number is measured: docs/METRICS.md and REPORT.md in the repo.

