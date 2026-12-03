"""Run models over the frozen benchmark set and store every raw output (resumable).

  python bench/run_bench.py --models qwen3-4b phi4-mini --runs 2
  python bench/run_bench.py --models qwen3-4b --runs 1 --no-constrained --tag unconstrained

Each call is one line in results/raw/<model>[__tag].jsonl. Nothing is filtered or dropped here:
failures are stored too, and scored by bench/score.py.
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

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from slm_analyzer.analyzer import SectionAnalyzer, parse_review  # noqa: E402
from slm_analyzer.backends import ReplayBackend, build_backend  # noqa: E402
from slm_analyzer.config import load_models  # noqa: E402
from slm_analyzer.quotes import verify_review  # noqa: E402


def load_set(path: Path) -> list[dict]:
    return [json.loads(l) for l in path.read_text(encoding="utf-8").splitlines() if l.strip()]


def done_keys(path: Path) -> set:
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

    cfg = load_models()
    items = load_set(Path(a.set))
    if a.items:
        items = [i for i in items if i["id"] in a.items]
    outdir = Path(a.outdir)
    outdir.mkdir(parents=True, exist_ok=True)
    host = {"platform": platform.platform(), "cpu_count": os.cpu_count(), "python": platform.python_version()}

    for key in a.models:
        out = outdir / f"{key}{'__' + a.tag if a.tag else ''}.jsonl"
        done = done_keys(out)
        todo = [(it, r) for r in range(a.start_run, a.start_run + a.runs) for it in items if (it["id"], r) not in done]
        if not todo:
            print(f"[{key}] nothing to do")
            continue
        backend = build_backend(cfg["models"][key])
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
                rec.update({"ok": False, "error": f"{type(e).__name__}: {e}", "traceback": traceback.format_exc()})
            with out.open("a", encoding="utf-8") as f:
                f.write(json.dumps(rec, ensure_ascii=False) + "\n")
            qc = (rec.get("quote_check") or {})
            print(f"[{key}] {n}/{len(todo)} {it['id']} run{r} ok={rec.get('ok')} "
                  f"quotes={qc.get('counts', {}).get('exact')}/{qc.get('total')} {time.time() - t0:.0f}s", flush=True)
        del an, backend


if __name__ == "__main__":
    main()
