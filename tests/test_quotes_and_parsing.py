"""Tests for the quote checker, the answer parser, chunking and the rule safety net.

Why these matter most: quote checking is what makes the reviews trustworthy, so it must neither reject correct
quotes (because of curly quotes, dashes or line breaks) nor accept invented ones. Each test below is a small,
hand-made example of one such case. Run with:  python -m pytest
"""
import json

from slm_analyzer.analyzer import SectionAnalyzer, parse_review, split_into_chunks
from slm_analyzer.backends import Backend, ChatResult
from slm_analyzer.quotes import check_quote, snap_quote

# A tiny source text with the things that often differ: a line break, a long dash and curly quotes.
SRC = "We trained the model on 12,000 images.\nIt reached an AUC of 0.97 — a “strong” result."


def test_exact_with_normalisation():
    """Straight vs curly quotes, "-" vs "—", and a quote across a line break still count as exact."""
    assert check_quote('reached an AUC of 0.97 - a "strong" result', SRC)["status"] == "exact"
    assert check_quote("We trained the model on 12,000 images. It reached", SRC)["status"] == "exact"


def test_near_miss_and_fabricated():
    """One number changed (12,000 -> 12,500) = near miss; a sentence that is not there at all = fabricated."""
    assert check_quote("We trained the model on 12,500 images.", SRC)["status"] == "near_miss"
    assert check_quote("The cohort included 300 patients from Berlin.", SRC)["status"] == "fabricated"


def test_snap_repairs_near_miss():
    """Repair replaces the near-miss quote with the real sentence, which then checks as exact."""
    fixed = snap_quote("We trained the model on 12,500 images.", SRC)
    assert fixed and check_quote(fixed, SRC)["status"] == "exact"


def test_parse_handles_fences_and_rejects_bad_schema():
    """JSON inside ```json fences is rescued (status "repaired"); JSON with missing fields is rejected."""
    good = {"summary": "s", "strengths": [], "issues": [], "suggested_improvements": []}
    rv, status, _ = parse_review("```json\n" + json.dumps(good) + "\n```")
    assert rv is not None and status == "repaired"
    rv, status, err = parse_review(json.dumps({"summary": "s"}))
    assert rv is None and status == "invalid" and "schema" in err


class FakeBackend(Backend):
    """A fake model that returns prepared answers in order, and records whether each call used the grammar."""
    name = "fake"

    def __init__(self, outputs):
        self.outputs = list(outputs)
        self.calls = []

    def chat(self, messages, *, schema, temperature, seed, max_tokens):
        self.calls.append(schema is not None)
        return ChatResult(self.outputs.pop(0), 100, 50, 0.1)


def test_retry_with_grammar_when_free_json_fails():
    """First call (no grammar) returns garbage -> second call uses the grammar -> success after 2 calls."""
    good = json.dumps({"summary": "s", "strengths": [{"point": "p", "quote": "We trained the model on 12,000 images."}],
                       "issues": [], "suggested_improvements": []})
    fb = FakeBackend(["not json at all", good])
    out = SectionAnalyzer(fb, constrained=False).analyze(SRC)
    assert out["ok"] and fb.calls == [False, True] and out["meta"]["n_calls"] == 2
    assert out["quote_check"]["accuracy"] == 1.0


def test_fallback_backend_used_when_primary_fails():
    """Main model returns broken JSON -> the fallback model's answer is used and this is recorded."""
    good = json.dumps({"summary": "s", "strengths": [], "issues": [], "suggested_improvements": []})
    out = SectionAnalyzer(FakeBackend(["{bad"]), fallback=FakeBackend([good])).analyze(SRC)
    assert out["ok"] and out["meta"]["used_fallback"]


def test_chunking_splits_long_text():
    """10 paragraphs of ~300 words split at an 800-token limit -> several chunks, none above the limit."""
    text = "\n\n".join(["word " * 300] * 10)
    chunks = split_into_chunks(FakeBackend([]), text, 800)
    assert len(chunks) >= 3 and all(len(c) // 4 <= 800 for c in chunks)


def test_format_only_latex_and_json_escape_damage():
    """Right words with LaTeX wrapping, or with a backslash turned into a control character by JSON, are
    "format_only": not counted as exact, but not called invented either."""
    src = r"Each drug enters through its kill rate \phi(c) and \frac{1}{3} of the dose."
    assert check_quote(r"its kill rate \(\phi(c)\) and", src)["status"] == "format_only"
    # "\frac" written inside JSON without escaping becomes form-feed + "rac"
    assert check_quote("kill rate \\phi(c) and \x0crac{1}{3} of the dose", src)["status"] == "format_only"


def test_quote_style_and_final_stop_are_not_content_changes():
    """Swapping " for ' and adding a final full stop do not change the content, so the quote stays exact."""
    src = 'Prior work documents an "alignment tax" in which training degrades them'
    assert check_quote("Prior work documents an 'alignment tax' in which training degrades them.", src)["status"] == "exact"
    assert check_quote(r"grid of L×L meters", r"a grid of L\times L meters")["status"] == "format_only"


def test_rules_find_missing_conditions_and_merge_with_exact_quotes():
    """The rules flag "annealed" with no temperature/time (but not the dried step, which has both) and the
    overclaim; merging upgrades the model's matching minor issue to major, adds the new one, and every quote
    stays exact."""
    from slm_analyzer.rules import merge, run_rules
    text = ("The powder was annealed in air. The film was dried at 80 °C for 2 h.\n\n"
            "This clearly demonstrates that the coating is ready for commercial use.")
    f = run_rules(text, "Methods")
    rules = [x["rule"] for x in f]
    assert rules.count("process_conditions") == 1 and "overclaim" in rules
    review = {"summary": "s", "strengths": [], "suggested_improvements": [],
              "issues": [{"point": "p", "severity": "minor", "quote": "The powder was annealed in air.", "suggestion": "x"}]}
    review, stats = merge(review, f)
    assert stats["upgraded"] == 1 and stats["added"] == 1
    assert all(check_quote(i["quote"], text)["status"] == "exact" for i in review["issues"])
