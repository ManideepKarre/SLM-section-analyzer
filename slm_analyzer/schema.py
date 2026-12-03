"""Output contract for one section review.

The same schema is used three ways:
1. As a Pydantic model, to validate whatever text a model returns.
2. As a JSON Schema, passed to llama.cpp / Ollama / OpenAI so the decoder is
   *forced* to emit valid JSON of this shape ("constrained decoding").
3. As documentation of the API response.
"""
from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field


class Strength(BaseModel):
    point: str = Field(description="One specific strength of this section.")
    quote: str = Field(description="Exact sentence or phrase copied verbatim from the section that supports the point.")


class Issue(BaseModel):
    point: str = Field(description="One specific problem in this section.")
    severity: Literal["major", "minor"]
    quote: str = Field(description="Exact text copied verbatim from the section where the problem appears.")
    suggestion: str = Field(description="Concrete fix for this problem.")


class SectionReview(BaseModel):
    summary: str = Field(description="2-4 sentence neutral summary of what the section says.")
    strengths: list[Strength]
    issues: list[Issue]
    suggested_improvements: list[str] = Field(description="Overall, prioritised improvements for the section.")


# Hand-written JSON Schema (rather than SectionReview.model_json_schema()) because
# OpenAI "strict" mode and llama.cpp's grammar converter both prefer a flat schema
# without $defs, with additionalProperties=false and every key required.
_STRENGTH = {
    "type": "object",
    "properties": {"point": {"type": "string"}, "quote": {"type": "string"}},
    "required": ["point", "quote"],
    "additionalProperties": False,
}
_ISSUE = {
    "type": "object",
    "properties": {
        "point": {"type": "string"},
        "severity": {"type": "string", "enum": ["major", "minor"]},
        "quote": {"type": "string"},
        "suggestion": {"type": "string"},
    },
    "required": ["point", "severity", "quote", "suggestion"],
    "additionalProperties": False,
}
JSON_SCHEMA: dict = {
    "type": "object",
    "properties": {
        "summary": {"type": "string"},
        "strengths": {"type": "array", "items": _STRENGTH},
        "issues": {"type": "array", "items": _ISSUE},
        "suggested_improvements": {"type": "array", "items": {"type": "string"}},
    },
    "required": ["summary", "strengths", "issues", "suggested_improvements"],
    "additionalProperties": False,
}
