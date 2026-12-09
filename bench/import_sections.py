"""Import sections you already have (e.g. Scivalon's curated papers) as plain-text files.

Each file in the folder is one section, named  <paper_id>__<section name>.txt  (for example
"smith2026__Methods.txt"). An optional first line "Title: ..." sets the paper title.
Writes data/sections/<id>.json and a benchmark set file you can pass to run_bench.py --set.

  python bench/import_sections.py --folder path/to/sections --out data/benchmark/curated_v1.jsonl

Why: Scivalon has its own papers (mostly chemistry). Plain .txt files are the simplest format anyone can produce,
so this script lets their sections be run through exactly the same benchmark as our arXiv sections, with no code
changes. The file name carries the paper id and the section name, so no extra spreadsheet is needed.
"""
from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--folder", required=True)
    ap.add_argument("--out", default=str(ROOT / "data/benchmark/curated_v1.jsonl"))
    a = ap.parse_args()
    items = []
    for f in sorted(Path(a.folder).glob("*.txt")):
        # "smith2026__Methods.txt" -> paper "smith2026", section "Methods"
        paper, _, section = f.stem.partition("__")
        text = f.read_text(encoding="utf-8").strip()
        title = paper
        if text.lower().startswith("title:"):
            first, _, text = text.partition("\n")
            title, text = first.split(":", 1)[1].strip(), text.strip()
        # Section id: lower-case, with anything that is not a letter or digit replaced by "-" (safe as a file name).
        sid = f"{paper}__{re.sub(r'[^a-z0-9]+', '-', (section or 'section').lower()).strip('-')}"
        s = {"id": sid, "paper_id": paper, "paper_title": title, "section_name": section or "Unknown", "text": text,
             "n_chars": len(text), "source_url": str(f.name), "license_note": "supplied by the user"}
        (ROOT / "data/sections" / f"{sid}.json").write_text(json.dumps(s, indent=1, ensure_ascii=False), encoding="utf-8")
        items.append({**s, "variant": "natural", "seeded": [], "split": "curated"})
    Path(a.out).write_text("".join(json.dumps(i, ensure_ascii=False) + "\n" for i in items), encoding="utf-8")
    print(f"imported {len(items)} sections -> {a.out}")


if __name__ == "__main__":
    main()
