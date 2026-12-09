"""Fallback test with a real model: force failures and show that the fallback triggers and works.

Primary = a backend that fails on purpose (slm_analyzer/testing.py). Fallback = the real qwen3-4b on CPU
(in production the fallback would usually be a stronger API model; qwen3-4b is used here so the test runs
offline and costs nothing). Also counts how often each fallback step was needed in the real benchmark.
Writes results/fallback/report.md and results/fallback/runs.jsonl.

  python bench/fallback_test.py            # add --no-model to only count benchmark usage

WHY THIS TEST
    The analyzer promises that when the small model fails, it retries or hands the section to another model.
    Failures are rare with real models, so we force them with fake broken models and watch what happens. Each row
    of the report shows the full "attempt trail" (which model was called and what went wrong), so a reader can see
    the fallback chain working step by step. The second table counts how often these steps were needed in the
    real benchmark, which shows how much the fallbacks matter in practice.
"""
from __future__ import annotations

import argparse
import glob
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from slm_analyzer.analyzer import SectionAnalyzer  # noqa: E402
from slm_analyzer.testing import BrokenBackend  # noqa: E402

SECTION = "2612.01930__discussion-and-limitations"
CASES = [  # (name, broken mode, constrained, fallback_quote_threshold)
    ("invalid output (prose, no JSON)", "prose", False, None),
    ("output cut off at the token limit", "truncated", True, None),
    ("valid JSON, wrong schema", "bad_schema", True, None),
    ("made-up quotes (quote accuracy below 60%)", "fake_quotes", True, 0.6),
]


def benchmark_usage() -> list[str]:
    """Count, per raw results file, how often each recovery step was used in the real benchmark runs."""
    L =["| Raw file | Calls | Truncation retries | Grammar retries (fallback 1) | Escalations (fallback 2) | Failed after all fallbacks | Chunked sections |",
         "|---|---|---|---|---|---|---|"]
    for f in sorted(glob.glob(str(ROOT / "results/raw/*.jsonl"))) + sorted(glob.glob(str(ROOT / "results/improve/*/*.jsonl"))):
        R = [json.loads(l) for l in open(f, encoding="utf-8") if l.strip()]
        tr = sum(any(a.get("retry_reason") == "truncated" for a in r["meta"]["attempts"]) for r in R)
        gr = sum((not r["constrained"]) and any(a.get("constrained") for a in r["meta"]["attempts"]) for r in R)
        L.append(f"| {Path(f).relative_to(ROOT)} | {len(R)} | {tr} | {gr} | {sum(r['meta']['used_fallback'] for r in R)} | "
                 f"{sum(not r['ok'] for r in R)} | {sum(r['meta']['n_chunks'] > 1 for r in R)} |")
    return L


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--no-model", action="store_true")
    a = ap.parse_args()
    out = ROOT / "results/fallback"
    out.mkdir(parents=True, exist_ok=True)
    L = ["# Fallback test", ""]
    if not a.no_model:
        from slm_analyzer.backends import build_backend
        from slm_analyzer.config import load_models
        fb = build_backend(load_models()["models"]["qwen3-4b"])
        s = json.loads((ROOT / "data/sections" / f"{SECTION}.json").read_text(encoding="utf-8"))
        L += [f"Section: `{SECTION}`. Primary model fails on purpose; fallback = real qwen3-4b.", "",
              "| Forced failure | Attempt trail (backend: parse status) | Fallback used | Final review valid | Final quotes exact | Time s |",
              "|---|---|---|---|---|---|"]
        with (out / "runs.jsonl").open("w", encoding="utf-8") as f:
            for name, mode, constrained, thr in CASES:
                an = SectionAnalyzer(BrokenBackend(mode), constrained=constrained, fallback=fb,
                                     fallback_quote_threshold=thr)
                res = an.analyze(s["text"], title=s["paper_title"], section_name=s["section_name"])
                trail = " → ".join(f"{x['backend']}: {x['parse_status']}" + (" (cut off)" if x.get("finish_reason") == "length" else "")
                                   for x in res["meta"]["attempts"])
                qc = res["quote_check"] or {}
                L.append(f"| {name} | {trail} | {res['meta']['used_fallback']} | {res['ok']} | "
                         f"{qc.get('counts', {}).get('exact', '-')}/{qc.get('total', '-')} | {res['meta']['latency_s']} |")
                f.write(json.dumps({"case": name, **res}, ensure_ascii=False) + "\n")
                print(L[-1], flush=True)
    L += ["", "## How often fallbacks were needed in the real benchmark", ""] + benchmark_usage()
    L += ["", "Fallback 1 = retry the same model with grammar-constrained decoding. Fallback 2 = escalate the section "
          "to another backend (not enabled in the benchmark runs, so it is 0 by design). With the grammar on, the only remaining "
          "way to get invalid output is a cut-off answer, which has its own retry."]
    (out / "report.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    print("\n".join(L))


if __name__ == "__main__":
    main()
