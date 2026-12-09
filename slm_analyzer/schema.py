"""Output contract for one section review.

The same schema is used three ways:
1. As a Pydantic model, to validate whatever text a model returns.
2. As a JSON Schema, passed to llama.cpp / Ollama / OpenAI so the decoder is
   *forced* to emit valid JSON of this shape ("constrained decoding").
3. As documentation of the API response.

WHY A FIXED SHAPE
    Scivalon's product needs to display the review in its own interface, so every review must have the same
    fields in the same format: a summary, a list of strengths, a list of issues (each with a severity and a
    suggestion) and a list of improvements. Free text would be impossible to display reliably. Each strength
    and issue must also carry a quote, so the reader can see where in the paper the point comes from.
"""
from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field


# The classes below are Pydantic models: Python descriptions of the review. When a model's JSON is loaded with
# SectionReview.model_validate(...), Pydantic checks every field and type and raises an error if anything is
# missing or wrong. The `description` texts also tell the model what each field should contain.

class Strength(BaseModel):
    point: str = Field(description="One specific strength of this section.")
    quote: str = Field(description="Exact sentence or phrase copied verbatim from the section that supports the point.")


class Issue(BaseModel):
    point: str = Field(description="One specific problem in this section.")
    # Only two levels, on purpose: "major" = could change the paper's conclusions, "minor" = worth fixing.
    # More levels made small models assign them almost at random.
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
# Length limits (maxLength / maxItems) were added in prompt v3 after iteration v2 showed 3/16 outputs cut off at
# the token limit because the model copied whole paragraphs as quotes. A quote cut at maxLength is still a
# verbatim prefix of the source, so it stays "exact". llama-cpp-python's own JSON-schema->grammar converter
# expands maxLength into a grammar too deeply nested to load, so for llama.cpp we use the hand-written GBNF
# grammar REVIEW_GBNF below (same shape and limits, using GBNF {m,n} repetition).
# The limits used below, and why:
#   quotes and points: at most 300 characters (one or two sentences; enough to locate the spot in the paper)
#   suggestions: at most 400 characters; summary: at most 800 characters (2-4 sentences)
#   1-3 strengths, 1-5 issues, 1-4 improvements: a focused review that fits the token budget and the screen.
#   "minItems": 1 forces the model to say at least one thing in each list instead of leaving it empty.
QUOTE_MAX = 300
_STRENGTH = {
    "type": "object",
    "properties": {"point": {"type": "string", "maxLength": 300}, "quote": {"type": "string", "maxLength": QUOTE_MAX}},
    "required": ["point", "quote"],
    "additionalProperties": False,
}
_ISSUE = {
    "type": "object",
    "properties": {
        "point": {"type": "string", "maxLength": 300},
        "severity": {"type": "string", "enum": ["major", "minor"]},
        "quote": {"type": "string", "maxLength": QUOTE_MAX},
        "suggestion": {"type": "string", "maxLength": 400},
    },
    "required": ["point", "severity", "quote", "suggestion"],
    "additionalProperties": False,
}
JSON_SCHEMA: dict = {
    "type": "object",
    "properties": {
        "summary": {"type": "string", "maxLength": 800},
        "strengths": {"type": "array", "items": _STRENGTH, "minItems": 1, "maxItems": 3},
        "issues": {"type": "array", "items": _ISSUE, "minItems": 1, "maxItems": 5},
        "suggested_improvements": {"type": "array", "items": {"type": "string", "maxLength": 300}, "minItems": 1,
                                   "maxItems": 4},
    },
    "required": ["summary", "strengths", "issues", "suggested_improvements"],
    "additionalProperties": False,
}


def strip_limits(schema):
    """Copy of a schema without length/count limits, for APIs whose strict mode rejects those keywords.

    OpenAI's strict mode does not accept maxLength/maxItems, and Ollama becomes very slow with them. Those
    backends get the schema without limits; the token limit and the prompt still keep the answer short.
    The function walks through the nested dicts and lists and drops only those four keys.
    """
    if isinstance(schema, dict):
        return {k: strip_limits(v) for k, v in schema.items() if k not in ("maxLength", "minLength", "maxItems", "minItems")}
    if isinstance(schema, list):
        return [strip_limits(x) for x in schema]
    return schema


# GBNF grammar equivalent to JSON_SCHEMA (with its limits) for llama.cpp.
# How to read it: each line "name ::= ..." defines what text is allowed at that point. While the model writes,
# llama.cpp only lets it choose next tokens that still fit these rules, so the result is always valid JSON in
# our shape. For example:
#   root       = the whole object: "summary", then "strengths", "issues", "suggested_improvements", in that order
#   {0,2}      = the part before may repeat 0 to 2 more times (so 1-3 strengths in total)
#   str300     = a JSON string of 1 to 300 characters
#   char       = any character except a raw quote, backslash or control character, or a valid escape like \n
#   ws         = up to 10 spaces/tabs/newlines (limited so the model cannot "stall" by writing endless spaces)
REVIEW_GBNF = r"""
root ::= "{" ws "\"summary\"" ws ":" ws str800 "," ws "\"strengths\"" ws ":" ws strengths "," ws "\"issues\"" ws ":" ws issues "," ws "\"suggested_improvements\"" ws ":" ws imps ws "}"
strengths ::= "[" ws strength (ws "," ws strength){0,2} ws "]"
strength ::= "{" ws "\"point\"" ws ":" ws str300 "," ws "\"quote\"" ws ":" ws str300 ws "}"
issues ::= "[" ws issue (ws "," ws issue){0,4} ws "]"
issue ::= "{" ws "\"point\"" ws ":" ws str300 "," ws "\"severity\"" ws ":" ws sev "," ws "\"quote\"" ws ":" ws str300 "," ws "\"suggestion\"" ws ":" ws str400 ws "}"
sev ::= "\"major\"" | "\"minor\""
imps ::= "[" ws str300 (ws "," ws str300){0,3} ws "]"
str300 ::= "\"" char{1,300} "\""
str400 ::= "\"" char{1,400} "\""
str800 ::= "\"" char{1,800} "\""
char ::= [^"\\\x7F\x00-\x1F] | "\\" (["\\/bfnrt] | "u" [0-9a-fA-F]{4})
ws ::= [ \t\n]{0,10}
"""
