"""Blind LLM-as-judge quality scores.

For every (item, model) review from run 0, a judge model sees the section text and ONE review with the model
name hidden, and scores it 1-5 on four rubric dimensions. Reviews are judged in random order.
Output: results/judge/<judge>.jsonl (resumable) and a per-model table appended to results/report_tables.md by score.py.

  export OPENAI_API_KEY=...
  python bench/judge.py --judge gpt-5-mini

Known bias: the judge is an OpenAI model, as is the baseline (possible self-preference). Treat scores as one
signal next to planted-flaw recall and manual review, not as ground truth.
"""
from __future__ import annotations

import argparse
import json
import os
import random
import time
from pathlib import Path

import httpx

ROOT = Path(__file__).resolve().parent.parent

RUBRIC = """You are an expert scientific peer reviewer evaluating the quality of an automated review of ONE paper section.
Read the section and the review. Judge only against the section text. Score each dimension 1-5:

- correctness: Are the issues real problems in this section (not misreadings, not things the section actually addresses)? 5 = all valid, 1 = mostly wrong.
- specificity: Do points name concrete claims, numbers or methods from this section rather than generic advice? 5 = all specific, 1 = generic.
- usefulness: Would the suggestions concretely help the authors improve this section? 5 = clearly actionable, 1 = useless.
- coverage: Does the review catch the most important weaknesses a careful expert would raise? 5 = all key ones, 1 = misses the main problems.

Return JSON only: {"correctness": n, "specificity": n, "usefulness": n, "coverage": n,
"invalid_issues": number of issues that are wrong or unsupported, "most_important_missed": "short text or none",
"rationale": "2-3 sentences"}"""

SCHEMA = {
    "type": "object",
    "properties": {k: {"type": "integer"} for k in ("correctness", "specificity", "usefulness", "coverage", "invalid_issues")}
    | {"most_important_missed": {"type": "string"}, "rationale": {"type": "string"}},
    "required": ["correctness", "specificity", "usefulness", "coverage", "invalid_issues", "most_important_missed",
                 "rationale"],
    "additionalProperties": False,
}


def strip_review(rv: dict) -> dict:
    """Remove anything that could reveal the model (repair bookkeeping) and use the model's original quotes."""
    out = {"summary": rv["summary"], "suggested_improvements": rv["suggested_improvements"]}
    out["strengths"] = [{"point": s["point"], "quote": s.get("quote_original", s["quote"])} for s in rv["strengths"]]
    out["issues"] = [{"point": i["point"], "severity": i["severity"], "quote": i.get("quote_original", i["quote"]),
                      "suggestion": i["suggestion"]} for i in rv["issues"]]
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--judge", default="gpt-5-mini")
    ap.add_argument("--models", nargs="*", help="default: every file in results/raw except tagged ablations")
    ap.add_argument("--run", type=int, default=0)
    a = ap.parse_args()
    key = os.environ["OPENAI_API_KEY"]
    items = {json.loads(l)["id"]: json.loads(l) for l in (ROOT / "data/benchmark/set_v1.jsonl").read_text(encoding="utf-8").splitlines() if l}
    files = [f for f in sorted((ROOT / "results/raw").glob("*.jsonl")) if "__" not in f.stem]
    if a.models:
        files = [f for f in files if f.stem in a.models]
    jobs = []
    for f in files:
        for l in f.read_text(encoding="utf-8").splitlines():
            r = json.loads(l)
            if r.get("run") == a.run and r.get("ok"):
                jobs.append((f.stem, r))
    out = ROOT / "results/judge" / f"{a.judge}.jsonl"
    out.parent.mkdir(parents=True, exist_ok=True)
    done = set()
    if out.exists():
        done = {(json.loads(l)["model"], json.loads(l)["item_id"]) for l in out.read_text().splitlines() if l}
    random.Random(7).shuffle(jobs)
    client = httpx.Client(timeout=300, headers={"Authorization": f"Bearer {key}"})
    for n, (model, r) in enumerate(jobs, 1):
        if (model, r["item_id"]) in done:
            continue
        it = items[r["item_id"]]
        user = (f"Paper: {it['paper_title']}\nSection: {it['section_name']}\n\nSECTION TEXT:\n<<<\n{it['text']}\n>>>\n\n"
                f"REVIEW TO EVALUATE (JSON):\n{json.dumps(strip_review(r['review']), ensure_ascii=False, indent=1)}")
        body = {"model": a.judge, "messages": [{"role": "system", "content": RUBRIC}, {"role": "user", "content": user}],
                "response_format": {"type": "json_schema", "json_schema": {"name": "judgement", "strict": True,
                                                                           "schema": SCHEMA}}}
        for attempt in range(4):
            resp = client.post("https://api.openai.com/v1/chat/completions", json=body)
            if resp.status_code == 429 and "insufficient_quota" in resp.text:
                raise SystemExit("OpenAI quota exhausted")
            if resp.status_code in (429, 500, 502, 503) and attempt < 3:
                time.sleep(5 * (attempt + 1))
                continue
            resp.raise_for_status()
            break
        d = resp.json()
        j = json.loads(d["choices"][0]["message"]["content"])
        rec = {"judge": a.judge, "model": model, "item_id": r["item_id"], "run": a.run, **j,
               "n_issues": len(r["review"]["issues"]), "usage": d.get("usage")}
        with out.open("a", encoding="utf-8") as f:
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")
        print(f"{n}/{len(jobs)} {model} {r['item_id']} C{j['correctness']} S{j['specificity']} "
              f"U{j['usefulness']} Cov{j['coverage']}", flush=True)


if __name__ == "__main__":
    main()
