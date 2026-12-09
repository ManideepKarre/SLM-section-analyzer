"""Fallback chain: grammar retry, truncation retry, escalation to a fallback backend (invalid output or bad quotes).

What these tests prove: every recovery step in analyzer.py does what it promises, and a failure is never hidden.
How: fake backends (no real model) return a broken or a good answer instantly, so each case is checked exactly
and the whole file runs in well under a second. Run all tests with:  python -m pytest
"""
import json

from slm_analyzer.analyzer import SectionAnalyzer
from slm_analyzer.backends import Backend, ChatResult
from slm_analyzer.testing import BrokenBackend

# A tiny two-sentence "section", and a correct review of it whose quotes are copied exactly from TEXT.
TEXT = ("We trained the model for ten epochs on the full training split. "
        "Accuracy on the test split reached 91.2 percent after the final epoch.")
GOOD = {"summary": "Training and test accuracy are reported.",
        "strengths": [{"point": "Clear setup", "quote": "We trained the model for ten epochs on the full training split."}],
        "issues": [{"point": "No variance", "severity": "minor",
                    "quote": "Accuracy on the test split reached 91.2 percent after the final epoch.",
                    "suggestion": "Report SD over seeds."}],
        "suggested_improvements": ["Add seeds."]}


class GoodBackend(Backend):
    """A fake model that always returns the correct review GOOD and counts how often it was called."""
    name = "good"
    is_local = True

    def __init__(self):
        self.calls = 0

    def chat(self, messages, **kw):
        self.calls += 1
        return ChatResult(json.dumps(GOOD), 100, 50, 0.01, {"finish_reason": "stop"})


def test_invalid_output_escalates_to_fallback():
    """Model writes prose instead of JSON -> retry with grammar -> still broken -> fallback model answers."""
    fb = GoodBackend()
    res = SectionAnalyzer(BrokenBackend("prose"), constrained=False, fallback=fb).analyze(TEXT)
    assert res["ok"] and res["meta"]["used_fallback"] and fb.calls == 1
    # unconstrained try, then grammar retry on the same model, then the fallback model
    assert [a["backend"] for a in res["meta"]["attempts"]] == ["broken-prose", "broken-prose", "good"]


def test_truncation_retries_with_bigger_budget():
    """Answer cut off at the token limit -> exactly one retry with more room, and the retry is labelled."""
    b =BrokenBackend("truncated")
    res = SectionAnalyzer(b, constrained=True, max_tokens=1000).analyze(TEXT)
    assert not res["ok"] and b.calls == 2
    assert res["meta"]["attempts"][1]["retry_reason"] == "truncated"


def test_bad_schema_without_fallback_fails_visibly():
    """Wrong JSON shape and no fallback -> the result says "not ok" and records why (never a fake success)."""
    res =SectionAnalyzer(BrokenBackend("bad_schema")).analyze(TEXT)
    assert not res["ok"] and res["review"] is None
    assert res["meta"]["attempts"][0]["parse_status"] == "invalid"


def test_made_up_quotes_trigger_fallback():
    """Valid review but its quotes are invented (accuracy below 60%) -> the fallback model is used instead."""
    fb =GoodBackend()
    res = SectionAnalyzer(BrokenBackend("fake_quotes"), fallback=fb, fallback_quote_threshold=0.6).analyze(TEXT)
    assert res["meta"]["used_fallback"] and res["quote_check"]["accuracy"] == 1.0


def test_good_output_never_calls_fallback():
    """A good answer must not trigger the (usually paid) fallback: that keeps the cost near zero."""
    fb =GoodBackend()
    res = SectionAnalyzer(GoodBackend(), fallback=fb, fallback_quote_threshold=0.6).analyze(TEXT)
    assert res["ok"] and not res["meta"]["used_fallback"] and fb.calls == 0


def test_cache_returns_identical_review(tmp_path):
    """Same input twice -> the model runs once and the second answer is identical (from the cache).
    Changing the section name or the temperature must NOT reuse the saved review. tmp_path = a temporary folder
    that pytest creates and deletes, so the test never touches the real cache."""
    from slm_analyzer.cache import ResultCache
    b = GoodBackend()
    an = SectionAnalyzer(b, cache=ResultCache(tmp_path))
    first = an.analyze(TEXT, title="T", section_name="Methods")
    second = an.analyze(TEXT, title="T", section_name="Methods")
    assert b.calls == 1 and not first["meta"]["cached"] and second["meta"]["cached"]
    assert second["review"] == first["review"]
    # any change to the input or settings is a different key
    an.analyze(TEXT, title="T", section_name="Results")
    SectionAnalyzer(b, cache=ResultCache(tmp_path), temperature=0.2).analyze(TEXT, title="T", section_name="Methods")
    assert b.calls == 3


def test_failures_are_not_cached(tmp_path):
    """A failed review is not saved, so the next request runs the model again instead of repeating the failure."""
    from slm_analyzer.cache import ResultCache
    b = BrokenBackend("bad_schema")
    an = SectionAnalyzer(b, cache=ResultCache(tmp_path))
    an.analyze(TEXT)
    an.analyze(TEXT)
    assert b.calls == 2 and not list(tmp_path.glob("*.json"))
