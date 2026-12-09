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
  (Also: "elided" = the quote uses "..." to skip words and every piece is exact; "too_short" = under 8 characters,
  too short to prove anything, for example a single word.)

WHY THIS FILE MATTERS
    A review is only useful if the reader can trust that the quoted sentence is really in the paper. Language
    models sometimes "quote" sentences that do not exist. This check is done by plain code, not by a model,
    so it cannot be fooled: a quote either is in the text or it is not. The "quote accuracy" numbers in the
    report come from here.

WHY WE NORMALISE FIRST
    Text copied out of a PDF and the model's copy can differ in ways that do not change the meaning: curly
    vs straight quotation marks, different dash characters, line breaks, a word split with a hyphen at the end
    of a line, upper/lower case. If we compared raw characters, correct quotes would be marked wrong. So both
    texts are cleaned the same way before comparing. Changed words are NOT forgiven.
"""
from __future__ import annotations

import re
import unicodedata

from rapidfuzz import fuzz

# rapidfuzz gives a similarity score from 0 to 100. 90 or more means "almost the same text, a word or two changed".
# Below 90 the quote is too different to be a copy, so it counts as made up (fabricated).
NEAR_MISS_THRESHOLD = 90.0
# Quotes shorter than 8 characters (for example "the" or "Table 1") would match almost any paper, so they prove
# nothing and are reported separately as "too_short".
MIN_QUOTE_CHARS = 8

# Character replacement table: curly single quotes -> ', curly double quotes and guillemets -> ",
# all kinds of hyphens/dashes/minus signs -> -, and special space characters (non-breaking, thin) -> normal space.
# These differ between the PDF text and what the model writes, but never change the meaning.
_TRANSLATE = str.maketrans({
    "‘": "'", "’": "'", "‚": "'", "‛": "'",
    "“": '"', "”": '"', "„": '"', "«": '"', "»": '"',
    "‐": "-", "‑": "-", "‒": "-", "–": "-", "—": "-", "−": "-",
    " ": " ", " ": " ", " ": " ",
})


def normalize(text: str) -> str:
    """Clean a text so that harmless formatting differences disappear (used on both the quote and the paper).

    NFKC turns look-alike characters into one standard form (for example the ligature "ﬁ" becomes "fi",
    which PDFs often contain). Then the table above unifies quotes, dashes and spaces, PDF line-break hyphens
    are joined, all whitespace becomes single spaces, and everything is lower-cased.
    """
    text = unicodedata.normalize("NFKC", text).translate(_TRANSLATE)
    text = re.sub(r"(\w)-\s*\n\s*(\w)", r"\1\2", text)  # de-hyphenate PDF line breaks
    text = re.sub(r"\s+", " ", text)
    text = text.replace('"', "'")  # models often swap " for ' to avoid JSON escaping; not a content change
    text = text.strip().strip("'").strip()
    return text.lower()


# When a model writes LaTeX such as "\text" or "\beta" inside JSON, the JSON reader turns "\t" into a TAB,
# "\b" into a backspace and so on. This table turns those control characters back into the letters they were.
_CTRL = {"\t": "\\t", "\x0c": "\\f", "\x08": "\\b", "\r": "\\r"}


def latex_normalize(text: str) -> str:
    """Normalisation that also forgives LaTeX/escaping differences (used only for the format_only class).

    Why: on chemistry papers the model often rewrites "5 × 10" as "5 \\times 10" or wraps formulas in $...$.
    The words are right, only the notation changed. We detect that case separately (format_only) so the
    report can say "right words, wrong formatting" instead of "made up". It is still not counted as exact.
    """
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
    """Return {'status', 'score', 'span'}; span is the best matching source substring for near misses.

    The checks go from strictest to loosest and stop at the first that matches:
    exact -> elided (with "...") -> format_only (LaTeX) -> near_miss / fabricated (fuzzy score).
    `_norm_source` lets verify_review clean the paper text once and reuse it for every quote (faster).
    """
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
    # Fuzzy search: find the part of the paper that looks most like the quote, and how similar it is (0-100).
    # partial_ratio compares the quote with every same-length window of the paper, so a short quote can match
    # inside a long paper.
    al = fuzz.partial_ratio_alignment(nq, ns)
    score = float(al.score) if al else 0.0
    span = ns[al.dest_start:al.dest_end] if al else None
    status = "near_miss" if score >= NEAR_MISS_THRESHOLD else "fabricated"
    return {"status": status, "score": round(score, 1), "span": span}


def verify_review(review: dict, source: str) -> dict:
    """Annotate every quote in a review dict and return summary counts.

    Checks the quote of every strength and every issue. Returns how many quotes fell in each class, the total,
    the strict accuracy (exact / total) and one detail line per quote, so a wrong quote can be found and shown.
    """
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
    (whitespace-collapsed, original casing). Returns None if nothing is close enough.

    Why: if the model changed one word of a real sentence, the reader is better served by the real sentence.
    We keep the paper's own spelling and capital letters (no lower-casing here), so the repaired quote looks
    exactly like the paper. Only near misses (score >= 90) are repaired; made-up quotes are never "fixed".
    """
    src = re.sub(r"\s+", " ", unicodedata.normalize("NFKC", source).translate(_TRANSLATE))
    q = re.sub(r"\s+", " ", unicodedata.normalize("NFKC", quote).translate(_TRANSLATE)).strip().strip('"')
    al = fuzz.partial_ratio_alignment(q, src, processor=str.lower)
    if not al or al.score < NEAR_MISS_THRESHOLD:
        return None
    span = src[al.dest_start:al.dest_end].strip()
    return span if len(span) >= MIN_QUOTE_CHARS else None
