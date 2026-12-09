"""Analyze one section from the command line.
  python -m slm_analyzer.cli --model qwen3-4b --file section.txt --title "..." --section Methods

Why a command line tool: it is the quickest way to try the analyzer on one text file without starting the web
service, and it prints the full result (review + meta) as JSON so it can be read or saved to a file.
Every option below maps directly to a setting of SectionAnalyzer (see analyzer.py for what each one does).
"""
from __future__ import annotations

import argparse  # reads the --options typed after the command
import json
import sys

from .analyzer import SectionAnalyzer
from .backends import build_backend
from .cache import ResultCache
from .config import load_models


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", help="key in configs/models.yaml")
    ap.add_argument("--file", required=True, help="text file with the section (or '-' for stdin)")
    ap.add_argument("--title", default="Unknown")
    ap.add_argument("--section", default="Unknown")
    ap.add_argument("--no-constrained", action="store_true", help="disable JSON-schema constrained decoding")
    ap.add_argument("--repair-quotes", action="store_true")
    ap.add_argument("--temperature", type=float, default=0.0, help="0 = deterministic (default)")
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--prompt", default="v3", choices=["v3", "v4"])
    ap.add_argument("--rules", action="store_true", help="merge the rule-based safety net")
    ap.add_argument("--cache", default="cache", help="cache directory, or 'off'")
    a = ap.parse_args(argv)
    cfg = load_models()
    # No --model given: use the default model named in configs/models.yaml (Qwen3-4B, the benchmark winner).
    key = a.model or cfg["default_model"]
    # "-" means: read the section from what is piped in (stdin), for example `type section.txt | python -m ...`.
    text = sys.stdin.read() if a.file == "-" else open(a.file, encoding="utf-8").read()
    an = SectionAnalyzer(build_backend(cfg["models"][key]), constrained=not a.no_constrained,
                         repair_quotes=a.repair_quotes, temperature=a.temperature, prompt_version=a.prompt,
                         rules=a.rules, cache=None if a.cache.lower() == "off" else ResultCache(a.cache))
    out = an.analyze(text, title=a.title, section_name=a.section, seed=a.seed)
    # The raw model text of failed attempts is useful for debugging but very long; leave it out of the printout.
    for att in out["meta"]["attempts"]:
        att.pop("raw_output", None)
    print(json.dumps(out, indent=2, ensure_ascii=False))


# Runs main() only when this file is started as a program, not when it is imported by other code.
if __name__ == "__main__":
    main()
