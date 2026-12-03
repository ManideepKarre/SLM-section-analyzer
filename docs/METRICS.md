# How every number in the report is computed

All metrics are produced by `bench/score.py` from the raw outputs in `results/raw/*.jsonl`. Nothing is
hand-edited. Failed calls stay in the denominator.

## Validity
- **Valid JSON %**: share of calls that returned a review matching the schema in `slm_analyzer/schema.py`
  (after at most one retry with grammar-constrained decoding). Crashes and timeouts count as invalid.
- **First-try parse**: how the *first* attempt parsed: `ok` (clean JSON), `repaired` (JSON wrapped in markdown
  or chatter, extracted automatically), `invalid`.

## Quote accuracy
Each strength and issue must carry a quote copied from the section. `slm_analyzer/quotes.py` classifies every quote:
- **exact**: appears in the section after light normalisation only (case, whitespace, curly vs straight quotes,
  dash types, line-break hyphens). This is the headline metric.
- **near-miss**: no exact match, but a fuzzy match of 90/100 or better exists, so one or two words were changed.
  Counted as wrong. The service can *repair* these by snapping to the real span; "exact after repair" shows
  the effect, and is reported separately so the raw model behaviour is never hidden.
- **fabricated**: nothing close exists in the section.
- **elided/short**: used "..." to stitch fragments, or under 8 characters. Counted as wrong.

## Seeded-flaw recall (objective quality)
Four sections are duplicated with two planted flaw sentences each (see `bench/make_benchmark_set.py`), e.g.
"All hyperparameters ... were selected by maximising performance on the held-out test set."
A flaw counts as **found** if any issue quotes the planted sentence (fuzzy >= 85) or describes it (flaw-specific
keywords plus partial overlap with the sentence). **As major %** = found *and* rated severity "major".
Limitation: 8 planted flaws per run is a small sample; planted sentences are more blatant than real flaws.

## Generic issues
Share of issues whose point matches a generic template ("The section could benefit from more detail..."). A
crude lower bound on generic feedback; the full judgement needs a human or judge-model review.

## Consistency
For every pair of runs of the same item (different seeds, temperature 0.2):
- **Issue overlap F1**: issues are greedily matched one-to-one; two issues match if their quotes overlap (fuzzy
  >= 85) or their descriptions are similar (token-set ratio >= 70). F1 of matched issues. 1.0 = same issues.
- **Summary similarity**: TF-IDF cosine similarity of the two summaries.
- **Avg diff in #issues**: absolute difference in the number of issues.

## Agreement with the baseline (once baseline outputs exist)
- **Baseline issues recovered**: share of the baseline's issues that the model also raised (same matching rule).
- **Issues also in baseline**: share of the model's issues that the baseline also raised.
Agreement is not the same as correctness: the baseline can be wrong too, so this is read together with
seeded-flaw recall and manual review of disagreements.

## Latency and cost
- **Latency**: wall-clock seconds per section, including retries, chunking and merge calls.
- **API cost** = input tokens x input price + output tokens x output price (prices in `configs/models.yaml`).
- **Local cost, laptop scenario** = latency x extra watts (35 W assumed) x electricity price (EUR 0.396/kWh).
  This is the marginal cost when the hardware is already owned.
- **Local cost, server scenario** = latency x hourly price of a 4-vCPU server (Hetzner CCX23, USD 0.137/h),
  assuming the server is busy all the time it is paid for (best case; idle time raises the real cost).
- **gpt4omini_equiv_usd**: what GPT-4o mini would charge for the same number of tokens. Used only until real
  baseline runs exist; token counts come from the local model's tokenizer, so it is an estimate.
