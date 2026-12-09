"""Download open-access arXiv papers (HTML version) and split them into sections.

Writes one JSON file per section to data/sections/<paper>__<section>.json with fields:
  id, paper_id, paper_title, section_name, text, n_chars, source_url, license_note

Usage:
  python bench/fetch_papers.py --ids 2612.03912 2611.38426 ...
  python bench/fetch_papers.py --list data/papers.txt
To use papers you already have (e.g. Scivalon's curated set as .txt files) see bench/import_sections.py.

Why arXiv HTML: arXiv papers are open access, so they can be used and shared legally, and the HTML version
keeps the section structure and real text. Extracting text from PDFs gives broken lines, merged columns and
garbled formulas, which would test the PDF reader instead of the model.
Why recent papers (2026 ids): the models were trained on older internet text. Recent papers cannot have been in
their training data, so the models cannot simply remember reviews or discussions of them.
"""
from __future__ import annotations

import argparse
import json
import re
import time
from pathlib import Path

import httpx
from bs4 import BeautifulSoup

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "data" / "sections"
RAW = ROOT / "data" / "raw"
# KEEP: section headings worth reviewing (introduction, methods, results, discussion ...).
# SKIP: parts that are not scientific content (acknowledgements, references, funding, appendices ...).
KEEP = re.compile(r"intro|related|background|method|approach|data|experiment|result|discussion|conclusion|"
                  r"evaluation|analysis|limitation|model|setup|study|design", re.I)
SKIP = re.compile(r"acknowledg|reference|appendix|supplement|author contribution|funding|declaration|"
                  r"ethics statement|data availability|code availability", re.I)


def clean(el) -> str:
    """Turn one HTML section into plain paragraphs of text.

    Removed: figures, tables, citations, footnotes and display equations, because they are not readable prose
    and would only confuse the model. Paragraphs of 40 characters or less (captions, leftovers) are dropped.
    Spaces before punctuation, left over from removed citations, are tidied up.
    """
    for bad in el.select("math, .ltx_Math, figure, table, .ltx_tabular, .ltx_bibliography, .ltx_note, "
                         "cite, .ltx_cite, .ltx_ref, sup, .ltx_equation, .ltx_equationgroup"):
        # Keep the alt-text of inline math so sentences stay readable, drop the rest.
        if bad.name == "math" and bad.get("alttext"):
            bad.replace_with(" " + bad["alttext"] + " ")
        else:
            bad.decompose()
    paras = []
    for p in el.select("p, li"):
        t = re.sub(r"\s+", " ", p.get_text(" ")).strip()
        t = re.sub(r"\s+([,.;:)])", r"\1", t).replace("( ", "(")
        if len(t) > 40:
            paras.append(t)
    return "\n\n".join(dict.fromkeys(paras))  # dedupe nested <li><p>


def fetch(arxiv_id: str, client: httpx.Client) -> list[dict]:
    """Download one paper (or reuse the saved copy in data/raw) and return its usable sections.

    The page is saved after the first download, so re-running the script does not download it again (faster,
    and polite to arXiv). Sections shorter than 800 characters are skipped as too short to review.
    """
    url =f"https://arxiv.org/html/{arxiv_id}"
    cache = RAW / f"{arxiv_id}.html"
    if cache.exists():
        html = cache.read_text(encoding="utf-8")
    else:
        r = client.get(url, follow_redirects=True)
        if r.status_code != 200:
            print(f"  ! {arxiv_id}: no HTML version (HTTP {r.status_code})")
            return []
        html = r.text
        cache.write_text(html, encoding="utf-8")
        time.sleep(3)  # be polite to arXiv
    soup = BeautifulSoup(html, "lxml")
    title_el = soup.select_one("h1.ltx_title")
    title = re.sub(r"\s+", " ", title_el.get_text(" ")).replace("Title:", "").strip() if title_el else arxiv_id
    out = []
    for sec in soup.select("section.ltx_section"):
        h = sec.find(["h2"])
        if not h:
            continue
        name = re.sub(r"^\s*[\dIVX]+\.?\s*", "", re.sub(r"\s+", " ", h.get_text(" "))).strip()
        if SKIP.search(name) or not KEEP.search(name):
            continue
        text = clean(sec)
        if len(text) < 800:
            continue
        slug = re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")[:40]
        out.append({"id": f"{arxiv_id}__{slug}", "paper_id": arxiv_id, "paper_title": title, "section_name": name,
                    "text": text, "n_chars": len(text), "source_url": url,
                    "license_note": "arXiv open access; see the paper's arXiv page for its licence"})
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--ids", nargs="*", default=[])
    ap.add_argument("--list")
    a = ap.parse_args()
    ids = list(a.ids)
    if a.list:
        ids += [l.split("#")[0].strip() for l in Path(a.list).read_text().splitlines() if l.split("#")[0].strip()]
    OUT.mkdir(parents=True, exist_ok=True)
    RAW.mkdir(parents=True, exist_ok=True)
    with httpx.Client(timeout=60, headers={"User-Agent": "slm-section-analyzer-benchmark/0.1"}) as c:
        for i in ids:
            secs = fetch(i, c)
            print(f"{i}: {len(secs)} sections")
            for s in secs:
                (OUT / f"{s['id']}.json").write_text(json.dumps(s, indent=1, ensure_ascii=False), encoding="utf-8")
                print(f"   - {s['section_name']} ({s['n_chars']} chars)")


if __name__ == "__main__":
    main()
