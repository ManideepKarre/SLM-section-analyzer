"""Long-section test: does chunking keep quality and quotes?

Takes sections above the chunk limit (3,000 tokens), plants ONE flaw in the LAST paragraph of each (so a model
that loses context late in the section would miss it), and reviews each section twice with qwen3-4b:
  - chunked: the normal service path (split at ~3,000 tokens, deterministic merge, one summary call)
  - whole:   the entire section in one call (context window raised to 12,288 tokens)
Writes results/long_sections/runs.jsonl (every output, failures included) and results/long_sections/report.md.

  python bench/long_section_test.py

WHY THIS TEST
    Real Results sections can be very long. The analyzer splits them into parts (see split_into_chunks in
    analyzer.py). That raises two worries: (1) does splitting lose problems near the end, and (2) do quotes stay
    correct after the parts are merged? Planting a known flaw in the LAST paragraph and checking whether it is
    found answers worry (1); the quote check answers worry (2). Comparing with the whole section in one call shows
    whether splitting is better or worse than not splitting.
"""
from __future__ import annotations

import json
import sys
import traceback
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "bench"))
from score import seeded_detection  # noqa: E402
from slm_analyzer.analyzer import SectionAnalyzer, estimate_tokens  # noqa: E402
from slm_analyzer.backends import LlamaCppBackend  # noqa: E402
from slm_analyzer.config import load_models  # noqa: E402
from slm_analyzer.quotes import normalize, verify_review  # noqa: E402

SECTIONS = ["2610.25295__results-and-discussion", "2611.35482__results-and-discussion", "2611.38426__methods"]
PLANT = ("data_exclusion", "Measurements that did not follow the expected trend were removed before the final "
                           "analysis shown here.")
OUT = ROOT / "results/long_sections"


def plant(text: str) -> str:
    """Add the planted flaw sentence at the end of the last paragraph (the hardest place for a model to notice)."""
    paras =text.split("\n\n")
    paras[-1] = paras[-1].rstrip() + " " + PLANT[1]
    return "\n\n".join(paras)


def position_share(review: dict, text: str) -> list[float]:
    """Relative position (0 = start, 1 = end) of each issue quote in the section; -1 if not found."""
    nt = normalize(text)
    out = []
    for i in review["issues"]:
        q = normalize(i.get("quote_original", i["quote"]))[:60]
        k = nt.find(q)
        out.append(round(k / len(nt), 2) if k >= 0 else -1)
    return out


def main():
    cfg = load_models()["models"]["qwen3-4b"]
    # A larger context window (12,288 tokens) only for this test, so the "whole" mode can fit an entire long section.
    be = LlamaCppBackend(model_path=cfg["model_path"], name="qwen3-4b", n_ctx=12288)
    OUT.mkdir(parents=True, exist_ok=True)
    runs_path = OUT / "runs.jsonl"
    done = {(json.loads(l)["section"], json.loads(l)["mode"]) for l in runs_path.read_text().splitlines()} \
        if runs_path.exists() else set()
    for sid in SECTIONS:
        s = json.loads((ROOT / "data/sections" / f"{sid}.json").read_text(encoding="utf-8"))
        text = plant(s["text"])
        # chunk 3000 = the normal service setting; chunk 20000 = larger than any test section, so it is never split.
        for mode, chunk in (("chunked", 3000), ("whole", 20000)):
            if (sid, mode) in done:
                continue
            an = SectionAnalyzer(be, chunk_tokens=chunk, repair_quotes=True)
            rec = {"section": sid, "mode": mode, "tokens": estimate_tokens(be, text)}
            try:
                res = an.analyze(text, title=s["paper_title"], section_name=s["section_name"], seed=0)
                rec |= {"ok": res["ok"], "review": res["review"], "meta": res["meta"]}
                if res["ok"]:
                    # Check the model's OWN quotes (before automatic repair), to measure the model honestly.
                    # json.loads(json.dumps(...)) makes a full copy, so the stored review is not changed.
                    raw = json.loads(json.dumps(res["review"]))
                    for k in ("strengths", "issues"):
                        for it in raw[k]:
                            it["quote"] = it.get("quote_original", it["quote"])
                    qc = verify_review(raw, text)
                    found, major = seeded_detection(res["review"], {"type": PLANT[0], "sentence": PLANT[1]})
                    rec |= {"quotes_exact": qc["counts"]["exact"], "quotes_total": qc["total"],
                            "planted_found": found, "planted_major": major,
                            "issue_positions": position_share(res["review"], text)}
            except Exception as e:  # logged, never hidden
                rec |= {"ok": False, "error": f"{type(e).__name__}: {e}", "trace": traceback.format_exc()[-1500:]}
            with runs_path.open("a", encoding="utf-8") as f:
                f.write(json.dumps(rec, ensure_ascii=False) + "\n")
            print(sid, mode, rec.get("ok"), rec.get("quotes_exact"), "/", rec.get("quotes_total"),
                  "planted:", rec.get("planted_found"), rec.get("meta", {}).get("latency_s"), flush=True)
    write_report(runs_path)


def write_report(runs_path: Path):
    """Write report.md with one row per section and mode (chunked / whole), failures included."""
    R =[json.loads(l) for l in runs_path.read_text().splitlines() if l.strip()]
    L = ["# Long-section test (qwen3-4b)", "",
         "Each section is above the 3,000-token chunk limit. One flaw was planted at the END of the last paragraph: "
         f"\"{PLANT[1]}\"", "",
         "| Section | ~Tokens | Mode | Chunks | Valid | Quotes exact | Exact or format-only | Planted flaw found | Issue positions (0=start, 1=end) | Time s |",
         "|---|---|---|---|---|---|---|---|---|---|"]
    for r in R:
        m = r.get("meta", {})
        if not r.get("ok"):
            L.append(f"| {r['section']} | {r['tokens']} | {r['mode']} | {m.get('n_chunks', '-')} | NO ({r.get('error', 'invalid output')[:80]}) | | | | | {m.get('latency_s', '')} |")
            continue
        raw = json.loads(json.dumps(r["review"]))
        for k in ("strengths", "issues"):
            for it in raw[k]:
                it["quote"] = it.get("quote_original", it["quote"])
        s = json.loads((ROOT / "data/sections" / f"{r['section']}.json").read_text(encoding="utf-8"))
        qc = verify_review(raw, plant(s["text"]))["counts"]
        L.append(f"| {r['section']} | {r['tokens']} | {r['mode']} | {m['n_chunks']} | yes | {r['quotes_exact']}/{r['quotes_total']} | "
                 f"{qc['exact'] + qc['format_only']}/{r['quotes_total']} | "
                 f"{'yes' + (' (major)' if r['planted_major'] else ' (minor)') if r['planted_found'] else 'no'} | "
                 f"{r['issue_positions']} | {m['latency_s']} |")
    (OUT / "report.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    print("\n".join(L))


if __name__ == "__main__":
    main()
