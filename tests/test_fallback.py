"""Fallback chain: grammar retry, truncation retry, escalation to a fallback backend (invalid output or bad quotes)."""
import json

from slm_analyzer.analyzer import SectionAnalyzer
from slm_analyzer.backends import Backend, ChatResult
from slm_analyzer.testing import BrokenBackend

TEXT = ("We trained the model for ten epochs on the full training split. "
        "Accuracy on the test split reached 91.2 percent after the final epoch.")
GOOD = {"summary": "Training and test accuracy are reported.",
        "strengths": [{"point": "Clear setup", "quote": "We trained the model for ten epochs on the full training split."}],
        "issues": [{"point": "No variance", "severity": "minor",
                    "quote": "Accuracy on the test split reached 91.2 percent after the final epoch.",
                    "suggestion": "Report SD over seeds."}],
        "suggested_improvements": ["Add seeds."]}


class GoodBackend(Backend):
    name = "good"
    is_local = True

    def __init__(self):
        self.calls = 0

    def chat(self, messages, **kw):
        self.calls += 1
        return ChatResult(json.dumps(GOOD), 100, 50, 0.01, {"finish_reason": "stop"})


def test_invalid_output_escalates_to_fallback():
    fb = GoodBackend()
    res = SectionAnalyzer(BrokenBackend("prose"), constrained=False, fallback=fb).analyze(TEXT)
    assert res["ok"] and res["meta"]["used_fallback"] and fb.calls == 1
    # unconstrained try, then grammar retry on the same model, then the fallback model
    assert [a["backend"] for a in res["meta"]["attempts"]] == ["broken-prose", "broken-prose", "good"]


def test_truncation_retries_with_bigger_budget():
    b = BrokenBackend("truncated")
    res = SectionAnalyzer(b, constrained=True, max_tokens=1000).analyze(TEXT)
    assert not res["ok"] and b.calls == 2
    assert res["meta"]["attempts"][1]["retry_reason"] == "truncated"


def test_bad_schema_without_fallback_fails_visibly():
    res = SectionAnalyzer(BrokenBackend("bad_schema")).analyze(TEXT)
    assert not res["ok"] and res["review"] is None
    assert res["meta"]["attempts"][0]["parse_status"] == "invalid"


def test_made_up_quotes_trigger_fallback():
    fb = GoodBackend()
    res = SectionAnalyzer(BrokenBackend("fake_quotes"), fallback=fb, fallback_quote_threshold=0.6).analyze(TEXT)
    assert res["meta"]["used_fallback"] and res["quote_check"]["accuracy"] == 1.0


def test_good_output_never_calls_fallback():
    fb = GoodBackend()
    res = SectionAnalyzer(GoodBackend(), fallback=fb, fallback_quote_threshold=0.6).analyze(TEXT)
    assert res["ok"] and not res["meta"]["used_fallback"] and fb.calls == 0


def test_cache_returns_identical_review(tmp_path):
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
    from slm_analyzer.cache import ResultCache
    b = BrokenBackend("bad_schema")
    an = SectionAnalyzer(b, cache=ResultCache(tmp_path))
    an.analyze(TEXT)
    an.analyze(TEXT)
    assert b.calls == 2 and not list(tmp_path.glob("*.json"))
