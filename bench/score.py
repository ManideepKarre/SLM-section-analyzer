"""Score every raw benchmark output and write results/summary.json + results/report_tables.md.

  python bench/score.py                 # all files in results/raw/
  python bench/score.py --baseline gpt-4o-mini   # also compute agreement with a baseline run

Metrics (all computed automatically, definitions in docs/METRICS.md):
  validity       share of calls that produced a schema-valid review
  quote accuracy share of quotes that appear verbatim in the section (strict), plus near-miss/fabricated
  seeded recall  share of planted flaws that the model flagged as an issue
  consistency    agreement between repeated runs of the same item (issue overlap, summary similarity)
  agreement      overlap of a model's issues with the baseline's issues (when a baseline exists)
  latency, tokens, cost per section

WHY THESE METRICS
    Scivalon's question is "can a small model replace GPT-4o mini at much lower cost and still be reliable?".
    Each metric answers one part of "reliable":
      - validity: can the product display the answer at all?
      - quote accuracy: can the reader trust the quotes? (checked by code, not by an AI)
      - seeded recall: does the model find problems we deliberately planted in the text? Because we planted them,
        we know the right answer, so this is an objective test of whether it finds real flaws.
      - consistency: does the same section get the same review twice?
      - agreement: how much does it overlap with what GPT-4o mini finds?
      - latency and cost: is it actually cheaper and fast enough?
    Everything is computed automatically, so the numbers can be re-created by anyone from the raw files.
"""
from __future__ import annotations

import argparse
import itertools
import json
import re
import statistics as st
import sys
from collections import defaultdict
from pathlib import Path

import yaml
from rapidfuzz import fuzz
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from slm_analyzer.quotes import normalize, verify_review  # noqa: E402

# Planted ("seeded") flaws: for each type of flaw we planted in a test section, the words an issue would use if
# it found that flaw. Used together with the quote position (see seeded_detection) to decide "found / not found".
# Example: for a planted "tuned on the test set" sentence, an issue mentioning "test set" or "leak" counts.
SEED_KEYWORDS = {
    "overclaim": r"prove|conclusive|superior|every existing|all possible|overclaim|overstat|generali[sz]",
    "test_set_tuning": r"test set|test-set|held-out|leak|tuned on|selected on",
    "causal_from_correlation": r"caus|correlat",
    "data_exclusion": r"remov|exclu|did not support|cherry|selective",
    "no_variance": r"single run|one random seed|one seed|single seed|variance|repeat|significan",
    # held-out flaw types (improvement round)
    "missing_growth_rate": r"rate|speed|lowering|pulling|mm/h|growth (rate|speed|condition)",
    "missing_cooling_rate": r"cool",
    "deployment_overclaim": r"validat|overclaim|overstat|without (any )?(further )?experiment|deploy|drug discovery",
    "unsupported_significance": r"significan|statistic|p-value|p value|test",
    "exclusion_vague": r"exclu|left out|remov|disagree|selection bias|cherry|filter",
    "eval_tuning": r"cutoff|threshold|tun|optimi|leak|evaluation (set|systems)|circular|best accuracy",
}
# A "generic" issue is advice that fits any paper, e.g. "The section could benefit from more detail". We count
# these because they look like a review but help nobody; a good model should name the exact missing detail.
GENERIC = re.compile(r"^(the )?(section|paper|authors?) (could|should|would|might) (benefit from |provide |include )?"
                     r"(more|additional|further) (detail|details|context|information|explanation|clarity)", re.I)


# ---- Small helpers --------------------------------------------------------------------------------------------
def load_raw(path: Path) -> list[dict]:
    """Read one raw results file (one JSON record per line, as written by run_bench.py)."""
    return [json.loads(l) for l in path.read_text(encoding="utf-8").splitlines() if l.strip()]


def pct(x, n):
    """x out of n as a percentage with one decimal; None when there is nothing to divide by."""
    return round(100.0 * x / n, 1) if n else None


def mean(xs):
    """Average that skips missing values (None), so one failed call does not break the whole number."""
    xs =[x for x in xs if x is not None]
    return round(st.mean(xs), 3) if xs else None


def quantile(xs, q):
    """The value below which a share q of the data lies (q=0.5 median, q=0.9 = "90% of sections were faster").

    We report p50/p90 latency next to the mean because a few very long sections can pull the mean up a lot;
    the median shows the typical case and p90 the slow case a user will sometimes see.
    Linear interpolation between the two nearest values, the usual definition.
    """
    xs =sorted(x for x in xs if x is not None)
    if not xs:
        return None
    k = (len(xs) - 1) * q
    lo, hi = int(k), min(int(k) + 1, len(xs) - 1)
    return round(xs[lo] + (xs[hi] - xs[lo]) * (k - lo), 2)


def issue_matches(a: dict, b: dict) -> bool:
    """Two issues are 'the same issue' if they quote overlapping text or describe the same problem.

    Test 1: their quotes point at the same place in the paper (fuzzy score >= 85 on quotes longer than 15 chars).
    Test 2: their descriptions use mostly the same words (token_set_ratio >= 70, word order ignored).
    Two tests because models describe the same problem in different words but often quote the same sentence,
    and vice versa. Thresholds were chosen by checking matched pairs by hand.
    """
    qa, qb = normalize(a.get("quote", "")), normalize(b.get("quote", ""))
    if len(qa) > 15 and len(qb) > 15 and fuzz.partial_ratio(qa, qb) >= 85:
        return True
    return fuzz.token_set_ratio(a.get("point", "").lower(), b.get("point", "").lower()) >= 70


def overlap_f1(A: list[dict], B: list[dict]) -> float | None:
    """Symmetric issue overlap between two lists (greedy one-to-one matching): F1 of matched issues.

    How: each issue in A is paired with the first unused matching issue in B (each issue can be used only once).
    precision = matched / len(A), recall = matched / len(B), F1 = their harmonic mean.
    1.0 = both runs raised the same issues; 0.0 = nothing in common. Used for consistency between runs.
    """
    if not A and not B:
        return 1.0
    if not A or not B:
        return 0.0
    used, m = set(), 0
    for a in A:
        for j, b in enumerate(B):
            if j not in used and issue_matches(a, b):
                used.add(j)
                m += 1
                break
    p, r = m / len(A), m / len(B)
    return 0.0 if m == 0 else 2 * p * r / (p + r)


def recall_of(reference: list[dict], candidate: list[dict]) -> float | None:
    """Share of the reference issues that also appear somewhere in the candidate's issues (e.g. how many of
    GPT-4o mini's issues the small model also found). None when the reference has no issues."""
    if not reference:
        return None
    return sum(any(issue_matches(r, c) for c in candidate) for r in reference) / len(reference)


def seeded_detection(review: dict, flaw: dict) -> tuple[bool, bool]:
    """(detected, flagged_major) for one planted flaw.

    An issue "finds" the flaw if EITHER
      - its quote is the planted sentence (quote_hit), OR
      - it uses the flaw's key words AND its description is at least loosely about that sentence (text_hit).
    Requiring both parts in text_hit stops a generic "statistics are missing" issue elsewhere from counting.
    flagged_major tells whether the model also judged it serious, which the planted flaws all are.
    """
    sent =normalize(flaw["sentence"])
    kw = re.compile(SEED_KEYWORDS[flaw["type"]], re.I)
    for iss in review.get("issues", []):
        q = normalize(iss.get("quote", ""))
        quote_hit = len(q) > 15 and fuzz.partial_ratio(q, sent) >= 85
        text_hit = bool(kw.search(iss.get("point", "") + " " + iss.get("suggestion", ""))) and \
            fuzz.partial_ratio(normalize(iss.get("point", "")), sent) >= 50
        if quote_hit or text_hit:
            return True, iss.get("severity") == "major"
    return False, False


def tfidf_sim(a: str, b: str) -> float:
    """How similar two summaries are, from 0 to 1, based on shared words (TF-IDF + cosine similarity).

    TF-IDF gives each word a weight (rare, informative words count more than "the" or "and"); cosine similarity
    compares the two weighted word lists. A simple, fast, well-known measure that needs no AI model.
    """
    try:
        m = TfidfVectorizer().fit_transform([a, b])
        return float(cosine_similarity(m[0], m[1])[0, 0])
    except ValueError:
        return 0.0


def cost_per_call(rec: dict, model_name: str, pricing: dict) -> dict:
    """What one review cost, in US dollars, under each cost scenario (prices come from configs/models.yaml).

    - API models: tokens x the list price per million tokens.
    - Local models, two scenarios:
        laptop electricity = seconds x extra watts the laptop draws while busy -> kWh x electricity price
                             (3.6e6 converts watt-seconds to kWh)
        rented CPU server  = seconds x the server's hourly price / 3600
      plus, for comparison, what the same tokens would have cost on GPT-4o mini.
    Several scenarios because "cost" depends on where the model runs; the report explains each one.
    """
    meta =rec.get("meta") or {}
    pin, pout, lat = meta.get("prompt_tokens", 0), meta.get("completion_tokens", 0), meta.get("latency_s") or 0
    api = pricing.get("api", {})
    if model_name in api:
        p = api[model_name]
        return {"api_usd": (pin * p["input"] + pout * p["output"]) / 1e6}
    loc = pricing.get("local", {})
    kwh = lat * loc.get("laptop_extra_watts", 35) / 3.6e6
    out = {"laptop_electricity_usd": kwh * loc.get("electricity_eur_per_kwh", 0.396) * loc.get("eur_to_usd", 1.16)}
    if loc.get("cpu_server_usd_per_hour"):
        out["cpu_server_usd"] = lat / 3600 * loc["cpu_server_usd_per_hour"]
    # What the same tokens would cost on GPT-4o mini (estimate, same prompt; token counts from this model's tokenizer)
    ref = api.get("gpt-4o-mini")
    if ref:
        out["gpt4omini_equiv_usd"] = (pin * ref["input"] + pout * ref["output"]) / 1e6
    return out


def score_model(name: str, recs: list[dict], items: dict, pricing: dict, baseline: dict | None) -> dict:
    """Compute every metric for one model from all its raw records. Returns one row of the summary."""
    # Re-check every quote with the current checker so all models are scored by identical rules,
    # whatever version of the checker was installed when the run happened.
    # The stored review already has near-miss quotes repaired (originals kept in "quote_original"), so the raw
    # model behaviour is measured on the originals and the repaired version separately.
    for r in recs:
        if r.get("ok") and r.get("review") and r["item_id"] in items:
            src = items[r["item_id"]]["text"]
            original = {k: ([{**x, "quote": x.get("quote_original", x["quote"])} for x in r["review"][k]])
                        for k in ("strengths", "issues")}
            r["quote_check"] = verify_review(original, src)
            r["quote_check_after_repair"] = verify_review(r["review"], src)
    # Validity: how many calls gave a usable review, and how the FIRST attempt went (ok / repaired / invalid).
    # The first attempt matters because every retry costs extra time.
    n = len(recs)
    ok = [r for r in recs if r.get("ok") and r.get("review")]
    parse = defaultdict(int)
    for r in recs:
        atts = (r.get("meta") or {}).get("attempts") or [{"parse_status": "crash"}]
        parse[atts[0].get("parse_status", "crash")] += 1
    # Quote accuracy: add up the quote classes (exact, near_miss, fabricated ...) over all reviews,
    # once for the model's own quotes (qc_tot) and once after automatic repair (qc_rep).
    qc_tot = defaultdict(int)
    qc_rep = defaultdict(int)
    for r in ok:
        for k, v in r["quote_check"]["counts"].items():
            qc_tot[k] += v
        if r.get("quote_check_after_repair"):
            for k, v in r["quote_check_after_repair"]["counts"].items():
                qc_rep[k] += v
    nq = sum(qc_tot.values())
    nq_rep = sum(qc_rep.values())

    issues = [i for r in ok for i in r["review"]["issues"]]
    n_generic = sum(bool(GENERIC.search(i.get("point", ""))) for i in issues)

    # seeded flaws: for every planted flaw in every reviewed section, was it found, and was it called major?
    det = maj = tot_seed = 0
    per_type = defaultdict(lambda: [0, 0])
    for r in ok:
        it = items.get(r["item_id"], {})
        for fl in it.get("seeded", []):
            d, mj = seeded_detection(r["review"], fl)
            tot_seed += 1
            det += d
            maj += mj
            per_type[fl["type"]][0] += d
            per_type[fl["type"]][1] += 1

    # consistency across runs: group the reviews by section, then compare every pair of runs of the same section
    # (itertools.combinations gives each pair once): issue overlap F1, summary similarity, difference in issue count.
    by_item = defaultdict(list)
    for r in ok:
        by_item[r["item_id"]].append(r)
    f1s, sums, cnt_diff = [], [], []
    for runs in by_item.values():
        for a, b in itertools.combinations(runs, 2):
            f1s.append(overlap_f1(a["review"]["issues"], b["review"]["issues"]))
            sums.append(tfidf_sim(a["review"]["summary"], b["review"]["summary"]))
            cnt_diff.append(abs(len(a["review"]["issues"]) - len(b["review"]["issues"])))

    # agreement with baseline: compare with GPT-4o mini's review of the same section, both ways:
    #   baseline_issue_recall       = share of GPT-4o mini's issues the model also raised
    #   issue_precision_vs_baseline = share of the model's issues that GPT-4o mini also raised
    # (GPT-4o mini is a reference, not the truth: a small model can find real issues it missed.)
    agree = None
    if baseline:
        recs_r, prec_r = [], []
        for r in ok:
            bl = baseline.get((r["item_id"], 0)) or baseline.get((r["item_id"], r["run"]))
            if bl:
                recs_r.append(recall_of(bl["review"]["issues"], r["review"]["issues"]))
                prec_r.append(recall_of(r["review"]["issues"], bl["review"]["issues"]))
        agree = {"baseline_issue_recall": mean(recs_r), "issue_precision_vs_baseline": mean(prec_r),
                 "n_compared": len(recs_r)}

    # Speed and cost: collected over ALL calls (also failed ones), because failed calls cost time and money too.
    lat = [(r.get("meta") or {}).get("latency_s") for r in recs if r.get("meta")]
    pin = [(r.get("meta") or {}).get("prompt_tokens") for r in recs if r.get("meta")]
    pout = [(r.get("meta") or {}).get("completion_tokens") for r in recs if r.get("meta")]
    costs = defaultdict(list)
    for r in recs:
        if r.get("meta"):
            for k, v in cost_per_call(r, name, pricing).items():
                costs[k].append(v)
    gen_speed = [(r["meta"]["completion_tokens"] / r["meta"]["latency_s"]) for r in recs
                 if r.get("meta") and r["meta"].get("latency_s")]

    return {
        "model": name, "calls": n, "items": len({r["item_id"] for r in recs}),
        "runs_per_item": round(n / max(1, len({r['item_id'] for r in recs})), 2),
        "valid_pct": pct(len(ok), n), "first_try_parse": dict(parse),
        "fallback_used": sum(1 for r in ok if (r.get("meta") or {}).get("used_fallback")),
        "quotes_total": nq,
        "quote_exact_pct": pct(qc_tot["exact"], nq), "quote_format_only_pct": pct(qc_tot["format_only"], nq),
        "quote_near_miss_pct": pct(qc_tot["near_miss"], nq),
        "quote_fabricated_pct": pct(qc_tot["fabricated"], nq),
        "quote_elided_or_short_pct": pct(qc_tot["elided"] + qc_tot["too_short"], nq),
        "quote_exact_after_repair_pct": pct(qc_rep["exact"], nq_rep) if nq_rep else None,
        "issues_per_review": mean([len(r["review"]["issues"]) for r in ok]),
        "strengths_per_review": mean([len(r["review"]["strengths"]) for r in ok]),
        "major_issue_pct": pct(sum(i.get("severity") == "major" for i in issues), len(issues)),
        "generic_issue_pct": pct(n_generic, len(issues)),
        "seeded_flaws": tot_seed, "seeded_recall_pct": pct(det, tot_seed), "seeded_major_pct": pct(maj, tot_seed),
        "seeded_by_type": {k: f"{v[0]}/{v[1]}" for k, v in per_type.items()},
        "consistency_issue_f1": mean(f1s), "consistency_summary_sim": mean(sums),
        "consistency_issue_count_diff": mean(cnt_diff), "consistency_pairs": len(f1s),
        "agreement": agree,
        "latency_mean_s": mean(lat), "latency_p50_s": quantile(lat, .5), "latency_p90_s": quantile(lat, .9),
        "prompt_tokens_mean": mean(pin), "completion_tokens_mean": mean(pout),
        "gen_tokens_per_s": mean(gen_speed),
        "cost_per_section_usd": {k: round(st.mean(v), 6) for k, v in costs.items()},
    }


def main():
    """Score every raw file in results/raw/, write summary.json (all numbers) and report_tables.md (tables)."""
    ap = argparse.ArgumentParser()
    ap.add_argument("--raw", default=str(ROOT / "results" / "raw"))
    ap.add_argument("--set", default=str(ROOT / "data" / "benchmark" / "set_v1.jsonl"))
    ap.add_argument("--baseline", help="raw file stem of the baseline model (e.g. gpt-4o-mini)")
    ap.add_argument("--out", default=str(ROOT / "results" / "summary.json"))
    a = ap.parse_args()
    items = {json.loads(l)["id"]: json.loads(l) for l in Path(a.set).read_text(encoding="utf-8").splitlines() if l}
    pricing = yaml.safe_load((ROOT / "configs" / "models.yaml").read_text())["pricing"]
    files = sorted(Path(a.raw).glob("*.jsonl"))
    baseline = None
    if a.baseline is None and (Path(a.raw) / "gpt-4o-mini.jsonl").exists():
        a.baseline = "gpt-4o-mini"  # default: compare against the baseline whenever its outputs exist
    if a.baseline:
        bl = load_raw(Path(a.raw) / f"{a.baseline}.jsonl")
        baseline = {(r["item_id"], r["run"]): r for r in bl if r.get("ok")}
    results = []
    for f in files:
        recs = load_raw(f)
        name = f.stem
        model_key = recs[0]["model"] if recs else name
        results.append(score_model(name, recs, items, pricing, baseline if name != a.baseline else None))
        results[-1]["model_key"] = model_key
    Path(a.out).write_text(json.dumps(results, indent=1), encoding="utf-8")
    write_tables(results, Path(a.out).with_name("report_tables.md"))
    print(Path(a.out).with_name("report_tables.md").read_text())


def write_tables(results: list[dict], path: Path):
    """Write the scores as Markdown tables (quality, consistency, agreement, speed/cost, judge scores).

    Markdown tables are plain text that GitHub shows as proper tables, so the report can be read directly on
    GitHub and copied into REPORT.md. The judge tables are read from results/judge/ (see bench/judge.py).
    """
    L =["## Quality and reliability", "",
         "| Model | Calls | Valid JSON % | Quotes exact % | Format-only % | Near-miss % | Fabricated % | Exact after repair % | "
         "Seeded flaws found % | ...as major % | Issues/review | Generic issues % |",
         "|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for r in results:
        L.append(f"| {r['model']} | {r['calls']} | {r['valid_pct']} | {r['quote_exact_pct']} | {r['quote_format_only_pct']} | {r['quote_near_miss_pct']} "
                 f"| {r['quote_fabricated_pct']} | {r['quote_exact_after_repair_pct']} | {r['seeded_recall_pct']} "
                 f"({r['seeded_flaws']}) | {r['seeded_major_pct']} | {r['issues_per_review']} | {r['generic_issue_pct']} |")
    L += ["", "## Consistency across repeated runs", "",
          "| Model | Run pairs | Issue overlap F1 | Summary similarity | Avg diff in #issues |", "|---|---|---|---|---|"]
    for r in results:
        L.append(f"| {r['model']} | {r['consistency_pairs']} | {r['consistency_issue_f1']} | "
                 f"{r['consistency_summary_sim']} | {r['consistency_issue_count_diff']} |")
    if any(r.get("agreement") for r in results):
        L += ["", "## Agreement with baseline issues", "", "| Model | Baseline issues recovered | Issues also in baseline | n |",
              "|---|---|---|---|"]
        for r in results:
            if r.get("agreement"):
                g = r["agreement"]
                L.append(f"| {r['model']} | {g['baseline_issue_recall']} | {g['issue_precision_vs_baseline']} | {g['n_compared']} |")
    L += ["", "## Speed and cost per section", "",
          "| Model | Latency mean s | p50 | p90 | Input tok | Output tok | Output tok/s | Cost per section (USD) |",
          "|---|---|---|---|---|---|---|---|"]
    for r in results:
        c = ", ".join(f"{k}={v:.6f}" for k, v in r["cost_per_section_usd"].items())
        L.append(f"| {r['model']} | {r['latency_mean_s']} | {r['latency_p50_s']} | {r['latency_p90_s']} | "
                 f"{r['prompt_tokens_mean']} | {r['completion_tokens_mean']} | {r['gen_tokens_per_s']} | {c} |")
    jdir = ROOT / "results" / "judge"
    for jf in sorted(jdir.glob("*.jsonl")) if jdir.exists() else []:
        recs = [json.loads(l) for l in jf.read_text(encoding="utf-8").splitlines() if l.strip()]
        by = defaultdict(list)
        for r in recs:
            by[r["model"]].append(r)
        L += ["", f"## Blind judge scores ({jf.stem}, 1-5, run 0)", "",
              "| Model | n | Correctness | Specificity | Usefulness | Coverage | Mean | Invalid issues / review |",
              "|---|---|---|---|---|---|---|---|"]
        rows = []
        for m, rs in by.items():
            dims = [mean([r[k] for r in rs]) for k in ("correctness", "specificity", "usefulness", "coverage")]
            rows.append((m, len(rs), *dims, round(st.mean(dims), 2), mean([r["invalid_issues"] for r in rs])))
        for row in sorted(rows, key=lambda x: -x[6]):
            L.append("| " + " | ".join(str(x) for x in row) + " |")
    path.write_text("\n".join(L) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
