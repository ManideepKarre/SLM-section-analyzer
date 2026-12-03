r"""Quote verification: does each quote really appear in the input section?

Three outcomes per quote:
  exact      - the quote is a substring of the section after light normalisation
               (unicode, curly quotes, dashes, whitespace, line-break hyphens, case).
               This is what we count as a CORRECT quote.
  near_miss  - not exact, but a fuzzy match >= NEAR_MISS_THRESHOLD exists (the model
               changed a word or two). Counted as WRONG in the strict metric, but reported
               separately because it can be auto-repaired by snapping to the real span.
  format_only - matches only after undoing formatting damage: LaTeX delimiters such as \( \) or $, and
               backslash sequences that JSON turned into control characters (a model writing "\text" inside
               a JSON string produces a TAB + "ext"). The words are right, the formatting is not. Reported
               separately from exact and NOT counted in the strict metric.
  fabricated - nothing close exists in the section.
"""
from __future__ import annotations

import re
import unicodedata

from rapidfuzz import fuzz

NEAR_MISS_THRESHOLD = 90.0
MIN_QUOTE_CHARS = 8

_TRANSLATE = str.maketrans({
    "‘": "'", "’": "'", "‚": "'", "‛": "'",
    "“": '"', "”": '"', "„": '"', "«": '"', "»": '"',
    "‐": "-", "‑": "-", "‒": "-", "–": "-", "—": "-", "−": "-",
    " ": " ", " ": " ", " ": " ",
})


def normalize(text: str) -> str:
    text = unicodedata.normalize("NFKC", text).translate(_TRANSLATE)
    text = re.sub(r"(\w)-\s*\n\s*(\w)", r"\1\2", text)  # de-hyphenate PDF line breaks
    text = re.sub(r"\s+", " ", text)
    text = text.replace('"', "'")  # models often swap " for ' to avoid JSON escaping; not a content change
    text = text.strip().strip("'").strip()
    return text.lower()


_CTRL = {"\t": "\\t", "\x0c": "\\f", "\x08": "\\b", "\r": "\\r"}


def latex_normalize(text: str) -> str:
    """Normalisation that also forgives LaTeX/escaping differences (used only for the format_only class)."""
    for k, v in _CTRL.items():
        text = text.replace(k, v)
    for k, v in {"\\times": "\u00d7", "\\pm": "\u00b1", "\\leq": "\u2264", "\\geq": "\u2265",
                 "\\approx": "\u2248", "\\%": "%"}.items():
        text = text.replace(k, v)
    text = normalize(text).rstrip(".,;: ")
    text = re.sub(r"\\[()\[\]]|\$", "", text)          # \( \) \[ \] $
    text = re.sub(r"\\(text|mathrm|mathbf|operatorname)\b", "", text)
    text = re.sub(r"[\\{}]", "", text)                    # remaining backslashes and braces
    return re.sub(r"\s+", "", text)


def check_quote(quote: str, source: str, _norm_source: str | None = None) -> dict:
    """Return {'status', 'score', 'span'}; span is the best matching source substring for near misses."""
    ns = _norm_source if _norm_source is not None else normalize(source)
    nq = normalize(quote).rstrip(".,;: ")  # a quote may add/drop the sentence-final full stop
    if len(nq) < MIN_QUOTE_CHARS:
        return {"status": "too_short", "score": 0.0, "span": None}
    if nq in ns:
        return {"status": "exact", "score": 100.0, "span": None}
    # Ellipsis inside a quote: accept only if every fragment is exact and in order.
    if "..." in nq or "…" in quote:
        parts = [p.strip() for p in re.split(r"\.\.\.|…", nq) if len(p.strip()) >= MIN_QUOTE_CHARS]
        pos, ok = 0, bool(parts)
        for p in parts:
            i = ns.find(p, pos)
            if i < 0:
                ok = False
                break
            pos = i + len(p)
        if ok:
            return {"status": "elided", "score": 95.0, "span": None}
    lq = latex_normalize(quote)
    if len(lq) >= MIN_QUOTE_CHARS and lq in latex_normalize(source):
        return {"status": "format_only", "score": 99.0, "span": None}
    al = fuzz.partial_ratio_alignment(nq, ns)
    score = float(al.score) if al else 0.0
    span = ns[al.dest_start:al.dest_end] if al else None
    status = "near_miss" if score >= NEAR_MISS_THRESHOLD else "fabricated"
    return {"status": status, "score": round(score, 1), "span": span}


def verify_review(review: dict, source: str) -> dict:
    """Annotate every quote in a review dict and return summary counts."""
    ns = normalize(source)
    counts = {"exact": 0, "format_only": 0, "elided": 0, "near_miss": 0, "fabricated": 0, "too_short": 0}
    details = []
    for kind in ("strengths", "issues"):
        for i, item in enumerate(review.get(kind, []) or []):
            q = (item or {}).get("quote", "") or ""
            res = check_quote(q, source, ns)
            counts[res["status"]] += 1
            details.append({"where": f"{kind}[{i}]", "quote": q, **res})
    total = sum(counts.values())
    return {
        "counts": counts,
        "total": total,
        # Strict accuracy: only character-exact (after normalisation) quotes count.
        "accuracy": (counts["exact"] / total) if total else None,
        "details": details,
    }


def snap_quote(quote: str, source: str) -> str | None:
    """Repair a near-miss quote by replacing it with the closest real span of the source
    (whitespace-collapsed, original casing). Returns None if nothing is close enough."""
    src = re.sub(r"\s+", " ", unicodedata.normalize("NFKC", source).translate(_TRANSLATE))
    q = re.sub(r"\s+", " ", unicodedata.normalize("NFKC", quote).translate(_TRANSLATE)).strip().strip('"')
    al = fuzz.partial_ratio_alignment(q, src, processor=str.lower)
    if not al or al.score < NEAR_MISS_THRESHOLD:
        return None
    span = src[al.dest_start:al.dest_end].strip()
    return span if len(span) >= MIN_QUOTE_CHARS else None
