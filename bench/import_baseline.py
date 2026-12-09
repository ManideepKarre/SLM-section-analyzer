"""Turn baseline outputs supplied by someone else (e.g. Scivalon's GPT-4o mini results) into a raw benchmark file.

Input: a JSONL or JSON list where each record has a section id and the model output. Field names are
configurable because we don't know the supplier's format yet:
  python bench/import_baseline.py provided.jsonl --id-field section_id --output-field response \
         --name gpt-4o-mini-provided
Output: results/raw/<name>.jsonl, scored by bench/score.py like any other model.
If their outputs use a different JSON shape (other key names), add a mapping in `to_review()`.

Why: the fairest baseline is the output of Scivalon's own production system. If they share it, this script
converts it into our raw format, so it is checked and scored by exactly the same code as our models.
"""
import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from slm_analyzer.analyzer import parse_review  # noqa: E402
from slm_analyzer.quotes import verify_review  # noqa: E402


def to_review(out):
    """Read one supplied output into a checked review, using the same parser as for our own models."""
    text =out if isinstance(out, str) else json.dumps(out)
    return parse_review(text)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("path")
    ap.add_argument("--id-field", default="section_id")
    ap.add_argument("--output-field", default="output")
    ap.add_argument("--run-field", default="run")
    ap.add_argument("--name", default="baseline-provided")
    ap.add_argument("--set", default=str(ROOT / "data" / "benchmark" / "set_v1.jsonl"))
    a = ap.parse_args()
    raw = Path(a.path).read_text(encoding="utf-8")
    # Accept both formats: a JSON list ([...]) or JSONL (one JSON object per line).
    recs = json.loads(raw) if raw.lstrip().startswith("[") else [json.loads(l) for l in raw.splitlines() if l.strip()]
    items = {json.loads(l)["id"]: json.loads(l) for l in Path(a.set).read_text(encoding="utf-8").splitlines() if l}
    out = ROOT / "results" / "raw" / f"{a.name}.jsonl"
    n_ok = 0
    with out.open("w", encoding="utf-8") as f:
        for r in recs:
            sid = r[a.id_field]
            review, status, err = to_review(r[a.output_field])
            text = items.get(sid, {}).get("text")
            rec = {"model": a.name, "item_id": sid, "run": int(r.get(a.run_field, 0)), "ok": review is not None,
                   "review": review, "quote_check": verify_review(review, text) if review and text else None,
                   "meta": {"prompt_tokens": r.get("prompt_tokens", 0), "completion_tokens": r.get("completion_tokens", 0),
                            "latency_s": r.get("latency_s"), "attempts": [{"parse_status": status, "error": err}]}}
            n_ok += rec["ok"]
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")
    print(f"imported {len(recs)} records ({n_ok} parsed) -> {out}")


if __name__ == "__main__":
    main()
