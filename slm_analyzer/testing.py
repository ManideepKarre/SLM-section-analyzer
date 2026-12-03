"""Fake backends that fail on purpose, used by the fallback tests (tests/test_fallback.py, bench/fallback_test.py)."""
from __future__ import annotations

import json

from .backends import Backend, ChatResult


class BrokenBackend(Backend):
    """Always returns unusable output. mode: 'prose' (no JSON), 'truncated' (cut-off JSON, finish_reason=length),
    'bad_schema' (valid JSON, wrong shape), 'fake_quotes' (valid review whose quotes are not in the text)."""

    is_local = True

    def __init__(self, mode: str = "prose", name: str | None = None):
        self.mode = mode
        self.name = name or f"broken-{mode}"
        self.calls = 0

    def chat(self, messages, *, schema, temperature, seed, max_tokens):
        self.calls += 1
        finish = "stop"
        if self.mode == "prose":
            text = "Sure! Here is my review of the section. Overall it is well written but lacks detail."
        elif self.mode == "truncated":
            text, finish = '{"summary": "The section describes', "length"
        elif self.mode == "bad_schema":
            text = json.dumps({"summary": "x", "issues": "none"})
        else:  # fake_quotes
            q = "This sentence was invented by the model and does not appear in the section at all."
            text = json.dumps({"summary": "A summary.", "strengths": [{"point": "p", "quote": q}],
                               "issues": [{"point": "p", "severity": "major", "quote": q, "suggestion": "s"},
                                          {"point": "p2", "severity": "minor", "quote": q + " Really.",
                                           "suggestion": "s"}],
                               "suggested_improvements": ["s"]})
        return ChatResult(text, 100, 20, 0.01, {"finish_reason": finish})
