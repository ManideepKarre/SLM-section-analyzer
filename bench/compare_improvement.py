"""Before/after table for the improvement round (qwen3-4b, no fine-tuning, CPU only).

Compares the original prompt (v3) with the improved analyzer (v4 prompt + severity rules + rule safety net,
optionally two-step) on the tuning set and on the held-out set. Also derives "v4 prompt only" from the v4+rules
runs by removing rule-added issues and undoing rule severity upgrades, so the two parts of the change can be
separated without extra model runs.

  python bench/compare_improvement.py        -> results/improve/comparison.md (+ .json)

Metrics per variant:
- planted flaws found %, found and marked major %   (same matcher as bench/score.py)
- quotes exact %: strict exact, and exact-or-format-only, for the model's own quotes (raw, before repair)
- issues per review, rule-added issues per review, major issues per review
- seconds per section (sum of all model calls for that section)

WHY A TUNING SET AND A HELD-OUT SET
    The improvements (v4 prompt, rules) were designed while looking at the tuning set, so they are bound to look
    good there. The held-out set was built only AFTER v4 was frozen, with different wording, so it shows how the
    improvement works on text it has never seen. That is the honest number. (In the report: 5/8 -> 8/8 on the
    tuning set, but only 0/12 -> 2/12 on held-out text.)
"""
from __future__ import annotations

import copy
import json
import statistics as st
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "bench"))
from score import seeded_detection  # noqa: E402
from slm_analyzer.quotes import verify_review  # noqa: E402


def load(p: Path) -> list[dict]:
    """Read a raw results file; an empty list if that variant has not been run yet."""
    if not p.exists():
        return []
    return [json.loads(l) for l in p.read_text(encoding="utf-8").splitlines() if l.strip()]


def items_of(p: Path) -> dict:
    """Read a benchmark set into {section id: section}."""
    return {json.loads(l)["id"]: json.loads(l) for l in p.read_text(encoding="utf-8").splitlines() if l.strip()}


def model_only(review: dict) -> dict:
    """The review as the v4 prompt alone produced it: drop rule-added issues, undo rule severity upgrades."""
    rv = copy.deepcopy(review)
    out = []
    for i in rv["issues"]:
        if i.get("source") == "rule":
            continue
        if i.pop("severity_upgraded_by", None):
            i["severity"] = "minor"
        out.append(i)
    rv["issues"] = out
    return rv


def raw_quotes(review: dict) -> dict:
    """Model quotes as written (before repair); rule quotes left out."""
    rv = model_only(review)
    for k in ("strengths", "issues"):
        for it in rv[k]:
            it["quote"] = it.get("quote_original", it["quote"])
    return rv


def summarise(recs: list[dict], items: dict, derive_model_only: bool = False) -> dict | None:
    """All numbers for one variant: planted flaws found, quote accuracy, issues per review, time per section.
    derive_model_only=True first removes what the rules added, to get the "v4 prompt only" numbers."""
    recs =[r for r in recs if r["item_id"] in items]
    if not recs:
        return None
    flaws = found = major = 0
    qc = {"exact": 0, "format_only": 0, "total": 0}
    n_iss, n_rule, n_major, lat, ok = [], [], [], [], 0
    for r in recs:
        lat.append(r["meta"]["latency_s"])
        if not r.get("ok"):
            continue
        ok += 1
        rv = model_only(r["review"]) if derive_model_only else r["review"]
        it = items[r["item_id"]]
        for f in it.get("seeded", []):
            d, m = seeded_detection(rv, f)
            flaws += 1
            found += d
            major += d and m
        v = verify_review(raw_quotes(r["review"]), it["text"])
        qc["exact"] += v["counts"]["exact"]
        qc["format_only"] += v["counts"]["format_only"]
        qc["total"] += v["total"]
        n_iss.append(len(rv["issues"]))
        n_rule.append(sum(i.get("source") == "rule" for i in rv["issues"]))
        n_major.append(sum(i["severity"] == "major" for i in rv["issues"]))
    p = lambda a, b: round(100 * a / b, 1) if b else None  # noqa: E731
    return {
        "calls": len(recs), "valid": ok, "planted_flaws": flaws,
        "found_pct": p(found, flaws), "found_major_pct": p(major, flaws), "found": found, "found_major": major,
        "quotes_exact_pct": p(qc["exact"], qc["total"]),
        "quotes_exact_or_format_pct": p(qc["exact"] + qc["format_only"], qc["total"]), "n_quotes": qc["total"],
        "issues_per_review": round(st.mean(n_iss), 2) if n_iss else None,
        "rule_issues_per_review": round(st.mean(n_rule), 2) if n_rule else None,
        "major_per_review": round(st.mean(n_major), 2) if n_major else None,
        "sec_per_section": round(st.mean(lat), 1), "sec_median": round(st.median(lat), 1),
    }


def main():
    tune_items = items_of(ROOT / "data/benchmark/set_v1.jsonl")
    held_items = items_of(ROOT / "data/benchmark/heldout_v1.jsonl")
    T, H = ROOT / "results/improve/tuning", ROOT / "results/improve/heldout"
    v3_tune = [r for r in load(ROOT / "results/raw/qwen3-4b.jsonl") if r["run"] == 0]
    # Each block = one data set; each line inside = (name in the table, raw results, derive "prompt only"?).
    variants = [
        ("Tuning set (16 sections, 4 seeded)", tune_items, [
            ("v3 original prompt (run 0)", v3_tune, False),
            ("v4 prompt only (derived)", load(T / "qwen3-4b__v4rules.jsonl"), True),
            ("v4 prompt + rules", load(T / "qwen3-4b__v4rules.jsonl"), False),
        ]),
        ("Held-out set (6 sections, 3 seeded, built after v4 was frozen)", held_items, [
            ("v3 original prompt", load(H / "qwen3-4b__v3.jsonl"), False),
            ("v4 prompt only (derived)", load(H / "qwen3-4b__v4rules.jsonl"), True),
            ("v4 prompt + rules", load(H / "qwen3-4b__v4rules.jsonl"), False),
            ("v4 + rules + two-step", load(H / "qwen3-4b__v4rules2step.jsonl"), False),
        ]),
    ]
    out, L = {}, ["# Improvement round: before / after (qwen3-4b, CPU, no fine-tuning)", "",
                  "Quotes are the model's own quotes before repair (rule quotes excluded, they are exact by "
                  "construction). Time = all model calls for one section on the 4-vCPU cloud container.", ""]
    for title, items, vs in variants:
        L += [f"## {title}", "",
              "| Variant | Calls | Planted flaws found | Found as major | Quotes exact | Exact or format-only | "
              "Issues/review | Rule issues/review | Major/review | s/section (mean, median) |",
              "|---|---|---|---|---|---|---|---|---|---|"]
        for name, recs, derive in vs:
            s = summarise(recs, items, derive)
            out[f"{title} | {name}"] = s
            if s is None:
                L.append(f"| {name} | not run yet | | | | | | | | |")
                continue
            L.append(f"| {name} | {s['calls']} | {s['found']}/{s['planted_flaws']} ({s['found_pct']}%) | "
                     f"{s['found_major']}/{s['planted_flaws']} ({s['found_major_pct']}%) | {s['quotes_exact_pct']}% | "
                     f"{s['quotes_exact_or_format_pct']}% | {s['issues_per_review']} | {s['rule_issues_per_review']} | "
                     f"{s['major_per_review']} | {s['sec_per_section']}, {s['sec_median']} |")
        L.append("")
    L += ["Notes: planted-flaw matching uses bench/score.py (quote overlap with the planted sentence, or a keyword "
          "plus text overlap). Held-out counts are small (6 planted flaws per run; runs 0 and 1 are pooled where both exist)."]
    (ROOT / "results/improve").mkdir(parents=True, exist_ok=True)
    (ROOT / "results/improve/comparison.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    (ROOT / "results/improve/comparison.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
    print("\n".join(L))


if __name__ == "__main__":
    main()
