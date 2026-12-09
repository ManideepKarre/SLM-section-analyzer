"""Run models over the frozen benchmark set and store every raw output (resumable).

  python bench/run_bench.py --models qwen3-4b phi4-mini --runs 2
  python bench/run_bench.py --models qwen3-4b --runs 1 --no-constrained --tag unconstrained

Each call is one line in results/raw/<model>[__tag].jsonl. Nothing is filtered or dropped here:
failures are stored too, and scored by bench/score.py.

WHY THE BENCHMARK IS SPLIT INTO "RUN" AND "SCORE"
    Running models is slow (minutes per section on a CPU); scoring is fast. By saving every raw answer first,
    we can change or fix the scoring later and re-score everything in seconds, without running any model again.
    It also means anyone can check our numbers from the saved files.

WHY "RESUMABLE"
    A full run takes hours. If the laptop sleeps or crashes, the script is simply started again: it reads which
    (section, run) pairs are already in the output file and only does the missing ones.

WHY SEVERAL RUNS PER SECTION
    Each run uses a different seed. Comparing the runs shows how consistent a model is, which Scivalon asked for.
"""
from __future__ import annotations

import argparse
import json
import platform
import os
import sys
import time
import traceback
from pathlib import Path

# ROOT = the project folder. Adding it to sys.path lets this script import slm_analyzer even when it is started
# as `python bench/run_bench.py` (Python would otherwise only look inside the bench folder).
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from slm_analyzer.analyzer import SectionAnalyzer, parse_review  # noqa: E402
from slm_analyzer.backends import ReplayBackend, build_backend  # noqa: E402
from slm_analyzer.config import load_models  # noqa: E402
from slm_analyzer.quotes import verify_review  # noqa: E402


def load_set(path: Path) -> list[dict]:
    """Read the benchmark set: one JSON line per section (id, paper title, section name, text, planted flaws ...)."""
    return [json.loads(l) for l in path.read_text(encoding="utf-8").splitlines() if l.strip()]


def done_keys(path: Path) -> set:
    """Which (section id, run number) pairs are already in the output file. This is what makes the run resumable."""
    if not path.exists():
        return set()
    return {(json.loads(l)["item_id"], json.loads(l)["run"]) for l in path.read_text(encoding="utf-8").splitlines()
            if l.strip()}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--models", nargs="+", required=True)
    ap.add_argument("--runs", type=int, default=1, help="repeats per item (different seeds) for consistency")
    ap.add_argument("--start-run", type=int, default=0)
    ap.add_argument("--set", default=str(ROOT / "data" / "benchmark" / "set_v1.jsonl"))
    ap.add_argument("--items", nargs="*", help="only these item ids")
    ap.add_argument("--temperature", type=float, default=0.2)
    ap.add_argument("--no-constrained", action="store_true")
    ap.add_argument("--tag", default="")
    ap.add_argument("--outdir", default=str(ROOT / "results" / "raw"))
    ap.add_argument("--prompt", default="v3", choices=["v3", "v4"])
    ap.add_argument("--rules", action="store_true", help="merge the rule-based safety net")
    ap.add_argument("--two-step", action="store_true", help="checklist audit call before the review")
    a = ap.parse_args()
    # Notes on the options above:
    #   --temperature 0.2 (not 0) by default here: the benchmark measures how much reviews vary between runs, which
    #     needs a little randomness; the web service itself uses 0 for fully repeatable answers.
    #   --tag: a label added to the output file name, so variants (e.g. unconstrained) do not mix with main runs.
    #   --prompt / --rules / --two-step: the improvement experiments (see slm_analyzer/prompts.py and rules.py).

    cfg = load_models()
    items = load_set(Path(a.set))
    if a.items:
        items = [i for i in items if i["id"] in a.items]
    outdir = Path(a.outdir)
    outdir.mkdir(parents=True, exist_ok=True)
    # Record the machine in every result: speed numbers mean nothing without knowing what computer produced them.
    host = {"platform": platform.platform(), "cpu_count": os.cpu_count(), "python": platform.python_version()}

    for key in a.models:
        # One output file per model (and tag), e.g. results/raw/qwen3-4b.jsonl. "Append" mode adds lines, so
        # earlier results are never overwritten.
        out = outdir / f"{key}{'__' + a.tag if a.tag else ''}.jsonl"
        done = done_keys(out)
        todo = [(it, r) for r in range(a.start_run, a.start_run + a.runs) for it in items if (it["id"], r) not in done]
        if not todo:
            print(f"[{key}] nothing to do")
            continue
        backend = build_backend(cfg["models"][key])
        # A replay backend has no live model (it only serves saved answers), so no analyzer is needed for it.
        an = None if isinstance(backend, ReplayBackend) else SectionAnalyzer(
            backend, constrained=not a.no_constrained, temperature=a.temperature, repair_quotes=True,
            prompt_version=a.prompt, rules=a.rules, two_step=a.two_step)
        print(f"[{key}] {len(todo)} calls", flush=True)
        for n, (it, r) in enumerate(todo, 1):
            t0 = time.time()
            rec = {"model": key, "tag": a.tag, "item_id": it["id"], "run": r, "seed": r,
                   "temperature": a.temperature, "constrained": not a.no_constrained, "host": host,
                   "prompt": a.prompt, "rules": a.rules, "two_step": a.two_step,
                   "timestamp": time.strftime("%Y-%m-%dT%H:%M:%S")}
            try:
                if an is None:  # replayed baseline outputs
                    res = backend.get(it["id"], r)
                    review, status, err = parse_review(res.text) if res else (None, "missing", "no record")
                    rec.update({"ok": review is not None, "review": review,
                                "quote_check": verify_review(review, it["text"]) if review else None,
                                "meta": {"prompt_tokens": res.prompt_tokens if res else 0,
                                         "completion_tokens": res.completion_tokens if res else 0,
                                         "latency_s": res.latency_s if res else None, "n_calls": 1,
                                         "attempts": [{"parse_status": status, "error": err}]}})
                else:
                    res = an.analyze(it["text"], title=it["paper_title"], section_name=it["section_name"], seed=r)
                    rec.update(res)
            except Exception as e:  # keep going, but record the crash
                # Why not stop: one crash should not cost hours of other results. The crash is written down with
                # its full traceback and counted as a failure in the score, so it is not hidden either.
                rec.update({"ok": False, "error": f"{type(e).__name__}: {e}", "traceback": traceback.format_exc()})
            # Write each result immediately (not at the end), so a crash or power cut loses at most one call.
            with out.open("a", encoding="utf-8") as f:
                f.write(json.dumps(rec, ensure_ascii=False) + "\n")
            qc = (rec.get("quote_check") or {})
            print(f"[{key}] {n}/{len(todo)} {it['id']} run{r} ok={rec.get('ok')} "
                  f"quotes={qc.get('counts', {}).get('exact')}/{qc.get('total')} {time.time() - t0:.0f}s", flush=True)
        # Free the model's memory before loading the next model; two 2.5 GB models at once may not fit in RAM.
        del an, backend


if __name__ == "__main__":
    main()
