"""Analyze one section from the command line.
  python -m slm_analyzer.cli --model qwen3-4b --file section.txt --title "..." --section Methods"""
from __future__ import annotations

import argparse
import json
import sys

from .analyzer import SectionAnalyzer
from .backends import build_backend
from .config import load_models


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", help="key in configs/models.yaml")
    ap.add_argument("--file", required=True, help="text file with the section (or '-' for stdin)")
    ap.add_argument("--title", default="Unknown")
    ap.add_argument("--section", default="Unknown")
    ap.add_argument("--no-constrained", action="store_true", help="disable JSON-schema constrained decoding")
    ap.add_argument("--repair-quotes", action="store_true")
    a = ap.parse_args(argv)
    cfg = load_models()
    key = a.model or cfg["default_model"]
    text = sys.stdin.read() if a.file == "-" else open(a.file, encoding="utf-8").read()
    an = SectionAnalyzer(build_backend(cfg["models"][key]), constrained=not a.no_constrained,
                         repair_quotes=a.repair_quotes)
    out = an.analyze(text, title=a.title, section_name=a.section)
    for att in out["meta"]["attempts"]:
        att.pop("raw_output", None)
    print(json.dumps(out, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
