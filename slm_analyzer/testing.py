"""Fake backends that fail on purpose, used by the fallback tests (tests/test_fallback.py, bench/fallback_test.py).

Why: the retry and fallback logic in analyzer.py only runs when a model misbehaves. Real models misbehave
rarely and unpredictably, so we cannot test that logic reliably with them. These fake "models" misbehave in
exactly one known way every time, which lets the tests prove that each failure is caught and handled.
They return instantly and need no model files, so the tests run in under a second on any computer.
"""
from __future__ import annotations

import json

from .backends import Backend, ChatResult


class BrokenBackend(Backend):
    """Always returns unusable output. mode: 'prose' (no JSON), 'truncated' (cut-off JSON, finish_reason=length),
    'bad_schema' (valid JSON, wrong shape), 'fake_quotes' (valid review whose quotes are not in the text).

    Each mode copies a real failure we saw from small models during the benchmark.
    """

    is_local = True

    def __init__(self, mode: str = "prose", name: str | None = None):
        self.mode = mode
        self.name = name or f"broken-{mode}"
        self.calls = 0  # counted so tests can check how many times the analyzer retried

    def chat(self, messages, *, schema, temperature, seed, max_tokens):
        self.calls += 1
        finish = "stop"
        if self.mode == "prose":
            # The model "chats" instead of writing JSON.
            text = "Sure! Here is my review of the section. Overall it is well written but lacks detail."
        elif self.mode == "truncated":
            # The answer stops in the middle because it hit the token limit.
            text, finish = '{"summary": "The section describes', "length"
        elif self.mode == "bad_schema":
            # Valid JSON, but the fields are wrong (no strengths, issues is a string instead of a list).
            text = json.dumps({"summary": "x", "issues": "none"})
        else:  # fake_quotes
            # A perfectly shaped review whose quotes do not exist in the paper (the worst case for trust).
            q = "This sentence was invented by the model and does not appear in the section at all."
            text = json.dumps({"summary": "A summary.", "strengths": [{"point": "p", "quote": q}],
                               "issues": [{"point": "p", "severity": "major", "quote": q, "suggestion": "s"},
                                          {"point": "p2", "severity": "minor", "quote": q + " Really.",
                                           "suggestion": "s"}],
                               "suggested_improvements": ["s"]})
        return ChatResult(text, 100, 20, 0.01, {"finish_reason": finish})
