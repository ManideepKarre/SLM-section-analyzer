# Glossary

Plain-language explanations of the terms used in this project.

**SLM (small language model).** An AI text model small enough to run on an ordinary computer, here with 1.7 to 8
billion parameters ("weights"). GPT-4o mini's size is not public, and it runs on OpenAI's servers. The models
here (Qwen3-4B, Phi-4-mini, Gemma 3 4B, Llama 3.2 3B, Qwen3-1.7B, Qwen2.5-7B) are open: anyone can download and
run them.

**Quantisation (Q4_K_M).** Storing the model's numbers with fewer bits so it needs less memory and runs faster,
at a small cost in quality. Normal storage uses 16 bits per number. Q4_K_M uses about 4–5 bits (the "K_M"
variant keeps the most sensitive parts more precise). A 4-billion-parameter model shrinks from about 8 GB to
2.5 GB.

**GGUF / llama.cpp / Ollama.** GGUF is the file format of a quantised model. llama.cpp is the program that runs
it on a normal processor. Ollama is an easy-to-install app built on llama.cpp (used for the Windows demo).

**CPU / GPU.** The CPU is a computer's normal processor. A GPU (graphics card) does the same maths much faster
in parallel. Everything here runs on CPU only, as the brief required.

**Token.** The unit a model reads and writes: roughly ¾ of a word. A paper section is about 1,500 tokens; a
review is about 500–900 tokens. Speed is measured in tokens per second, cost in price per million tokens.

**Constrained decoding (JSON grammar).** While the model writes, every next word-piece that would break the
required output format is blocked. The output therefore always has the right structure (summary, strengths,
issues…) and can't come out as broken JSON. The format also limits lengths, so the model can't write a
paragraph-long "quote".

**Temperature.** How much randomness the model uses when picking the next word. 0 = always take the most likely
word. Higher = more varied answers. The benchmark used 0.2, to measure how much answers vary; the service uses 0.

**Greedy decoding.** Writing at temperature 0: always choosing the single most likely next word. On the same
computer and software, the same input then gives the same output every time.

**Seed.** The starting number for the random choices. Same seed + same settings = same "random" choices. The
benchmark used different seeds per run to see how much reviews change.

**Cache.** A store of finished reviews. If the exact same section is sent again with the same settings, the saved
review is returned instantly instead of running the model again. Here the cache is a folder of JSON files, one
per input, named by a fingerprint (hash) of the text and settings.

**Latency.** How long one review takes, from sending the section to getting the answer, in seconds. "p90" = 90%
of reviews were at least this fast.

**Quote check: exact / format-only / near-miss / fabricated.** Every quote is compared with the section.
*Exact*: word for word (ignoring spacing and quote-mark style). *Format-only*: same words, but a symbol or
formatting differs (for example LaTeX vs Unicode). *Near-miss*: almost the same (≥ 90% similar, for example a
dropped word). *Fabricated*: not in the text. Near-misses are "repaired" by replacing them with the real
sentence; the model's version is kept for transparency.

**Planted flaw (seeded flaw).** A problem we deliberately wrote into a copy of a real section, for example
"We report results from a single run with one random seed", so we know for sure it is there and can count
whether a model finds it. This gives an objective quality measure without a human expert.

**Held-out set.** Test sections kept aside and only used *after* all changes were final, from papers never looked
at during development. If a change only helps on the examples it was built from, the held-out set shows it.
Here: 6 sections from 2 new papers, with 6 planted flaws in new wording.

**Tuning set.** The sections that were looked at while improving the prompt and rules. Results on it are
optimistic by nature.

**Blind judge (LLM-as-judge).** A separate, stronger AI model (GPT-5 mini) that reads the section and one review,
without being told which model wrote it, and scores it 1–5 on correctness, specificity, usefulness and coverage.
It is one signal among several, because AI judges have their own biases.

**Consistency (issue overlap F1).** Run the same section twice with different seeds and count how many issues
appear in both reviews: 1.0 = identical lists, 0 = nothing in common.

**Prompt v3 / v4.** The written instructions given to the model. v3 is the benchmarked default. v4 adds a checklist
per section type (for example "are temperatures and times given?") and rules for what counts as a major issue.

**Rule-based safety net.** Simple text patterns that run next to the model and flag obvious problems ("proves",
"ready for commercial use", a heating step without a temperature). Cheap, predictable and exact, but only catches
wording it was written for.

**Chunking.** Splitting a long section into parts of about 3,000 tokens, reviewing each, and merging the results,
because small models pay less attention to the end of a long text.

**Fallback.** What happens when the model's answer is unusable: try again with stricter settings, and optionally
send the section to another model.

**Break-even.** The speed at which the local model would cost exactly the target amount (here: 80% less than
GPT-4o mini).
