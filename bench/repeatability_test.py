"""Repeatability test: analyse the same section many times and count identical outputs.

(a) cache OFF, deterministic settings (temperature 0, seed 0, prompt v3, same model file): every call runs the
    model again, so this tests whether the model + llama.cpp themselves are deterministic.
(b) cache ON: the first call runs the model and saves the review; the others must return the identical saved
    review (meta.cached = true).
"Identical" = the review JSON (summary, strengths, issues, improvements, quotes) is byte-for-byte equal.
Timing and other bookkeeping in meta are not compared.
Writes results/repeatability/runs.jsonl (resumable) and results/repeatability/report.md.

  python bench/repeatability_test.py

WHY THIS TEST
    Scivalon asked for consistent output: the same section must give the same review. This test proves it with
    numbers instead of a promise: 25 runs on the same section, and we count how many are exactly identical.
    Two modes are tested because they answer two different questions:
      (a) is the model itself deterministic? (useful if the cache is ever cleared or not used)
      (b) does the cache guarantee identical answers? (what a user of the service actually gets)
    "Identical" is checked with a SHA-256 fingerprint of the review (see digest()), so even a one-character
    difference counts as different.
"""
from __future__ import annotations

import collections
import hashlib
import json
import shutil
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from slm_analyzer.analyzer import SectionAnalyzer  # noqa: E402
from slm_analyzer.backends import LlamaCppBackend  # noqa: E402
from slm_analyzer.cache import ResultCache  # noqa: E402
from slm_analyzer.config import load_models  # noqa: E402

# (section id, uncached runs). The long section (2 chunks, ~7 min per run) gets 10 runs to fit the time budget.
PLAN = [("2612.01930__discussion-and-limitations", 25), ("2612.03912__results", 25),
        ("2611.35482__results-and-discussion", 10)]
N_CACHED = 25
OUT = ROOT / "results/repeatability"


def digest(review: dict | None) -> str:
    """Short fingerprint of a review (first 16 characters of its SHA-256). Equal fingerprints = identical reviews.
    sort_keys=True makes the JSON text independent of key order, so only real content differences count."""
    return hashlib.sha256(json.dumps(review, sort_keys=True, ensure_ascii=False).encode()).hexdigest()[:16] \
        if review else "INVALID"


def main():
    cfg = load_models()["models"]["qwen3-4b"]
    be = LlamaCppBackend(model_path=cfg["model_path"], name="qwen3-4b")
    OUT.mkdir(parents=True, exist_ok=True)
    runs = OUT / "runs.jsonl"
    done = collections.Counter()
    if runs.exists():
        for l in runs.read_text().splitlines():
            r = json.loads(l)
            done[(r["section"], r["mode"])] += 1
    for sid, n in PLAN:
        s = json.loads((ROOT / "data/sections" / f"{sid}.json").read_text(encoding="utf-8"))
        kw = dict(title=s["paper_title"], section_name=s["section_name"], seed=0)
        # (a) no cache: a fresh analyzer per call, deterministic defaults
        for i in range(done[(sid, "no_cache")], n):
            t0 = time.perf_counter()
            res = SectionAnalyzer(be, repair_quotes=True).analyze(s["text"], **kw)
            log(runs, sid, "no_cache", i, res, time.perf_counter() - t0)
        # (b) cache on, in a fresh temporary cache directory
        if done[(sid, "cache")] < N_CACHED:
            tmp = tempfile.mkdtemp()
            an = SectionAnalyzer(be, repair_quotes=True, cache=ResultCache(tmp))
            for i in range(N_CACHED):
                t0 = time.perf_counter()
                res = an.analyze(s["text"], **kw)
                log(runs, sid, "cache", i, res, time.perf_counter() - t0)
            shutil.rmtree(tmp)
    report(runs)


def log(path, sid, mode, i, res, wall):
    """Append one run to runs.jsonl. The full review is stored for every uncached run (to inspect differences)
    and only once for cached runs (they are identical by design, so storing all 25 would just waste space)."""
    rec ={"section": sid, "mode": mode, "i": i, "ok": res["ok"], "digest": digest(res["review"]),
           "cached": res["meta"].get("cached"), "latency_s": round(wall, 3),
           "n_chunks": res["meta"]["n_chunks"], "review": res["review"] if i == 0 or mode == "no_cache" else None}
    with path.open("a", encoding="utf-8") as f:
        f.write(json.dumps(rec, ensure_ascii=False) + "\n")
    print(sid, mode, i, rec["digest"], rec["cached"], rec["latency_s"], flush=True)


def report(runs):
    """Write report.md: per section and mode, how many runs equal run 1 and how many different outputs exist."""
    R =[json.loads(l) for l in runs.read_text().splitlines() if l.strip()]
    L = ["# Repeatability test (qwen3-4b, temperature 0, seed 0, prompt v3, same GGUF file)", "",
         "| Section | Chunks | Mode | Runs | Identical to run 1 | Distinct outputs | Served from cache | Mean wall-clock s/call |",
         "|---|---|---|---|---|---|---|---|"]
    for sid, _ in PLAN:
        for mode in ("no_cache", "cache"):
            rs = [r for r in R if r["section"] == sid and r["mode"] == mode]
            if not rs:
                continue
            first = rs[0]["digest"]
            L.append(f"| {sid} | {rs[0]['n_chunks']} | {'cache off' if mode == 'no_cache' else 'cache on'} | {len(rs)} | "
                     f"{sum(r['digest'] == first for r in rs)}/{len(rs)} | {len(set(r['digest'] for r in rs))} | "
                     f"{sum(bool(r['cached']) for r in rs)} | {sum(r['latency_s'] for r in rs) / len(rs):.2f} |")
    (OUT / "report.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    print("\n".join(L))


if __name__ == "__main__":
    main()
