"""The section analyzer: prompt -> model -> parse/validate -> verify quotes -> (repair / fallback).

Every step that can fail is recorded in `meta`, so the benchmark can count failures instead of hiding them.
"""
from __future__ import annotations

import json
import re
from typing import Any

from pydantic import ValidationError

from . import prompts
from .backends import Backend
from .quotes import check_quote, snap_quote, verify_review
from .schema import JSON_SCHEMA, SectionReview

SUMMARY_SCHEMA = {"type": "object", "properties": {"summary": {"type": "string"}},
                  "required": ["summary"], "additionalProperties": False}


def parse_review(text: str) -> tuple[dict | None, str, str | None]:
    """Return (review_dict, status, error). status: ok | repaired | invalid."""
    status = "ok"
    try:
        obj = json.loads(text)
    except json.JSONDecodeError:
        # Common small-model habits: ```json fences, chatter before/after the object, <think> blocks.
        cleaned = re.sub(r"<think>.*?</think>", "", text, flags=re.S)
        m = re.search(r"\{.*\}", cleaned, flags=re.S)
        if not m:
            return None, "invalid", "no JSON object found"
        try:
            obj = json.loads(m.group(0))
            status = "repaired"
        except json.JSONDecodeError as e:
            return None, "invalid", f"json error: {e}"
    try:
        review = SectionReview.model_validate(obj).model_dump()
    except ValidationError as e:
        return None, "invalid", f"schema error: {str(e)[:300]}"
    return review, status, None


def estimate_tokens(backend: Backend, text: str) -> int:
    f = getattr(backend, "count_tokens", None)
    return f(text) if f else max(1, len(text) // 4)


def split_into_chunks(backend: Backend, text: str, max_tokens: int) -> list[str]:
    """Split on paragraph boundaries into chunks of at most ~max_tokens (sentences if a paragraph is huge)."""
    paras = [p.strip() for p in re.split(r"\n\s*\n", text) if p.strip()]
    units: list[str] = []
    for p in paras:
        if estimate_tokens(backend, p) > max_tokens:
            units.extend(s for s in re.split(r"(?<=[.!?])\s+", p) if s)
        else:
            units.append(p)
    chunks, cur, cur_t = [], [], 0
    for u in units:
        t = estimate_tokens(backend, u)
        if cur and cur_t + t > max_tokens:
            chunks.append("\n\n".join(cur))
            cur, cur_t = [], 0
        cur.append(u)
        cur_t += t
    if cur:
        chunks.append("\n\n".join(cur))
    return chunks


class SectionAnalyzer:
    def __init__(self, backend: Backend, *, constrained: bool = True, temperature: float = 0.0,
                 max_tokens: int = 1600, chunk_tokens: int = 3000, repair_quotes: bool = False,
                 fallback: Backend | None = None, fallback_quote_threshold: float | None = None,
                 prompt_version: str = "v3", rules: bool = False, two_step: bool = False,
                 cache=None):
        self.backend = backend
        self.constrained = constrained
        self.temperature = temperature
        self.max_tokens = max_tokens
        self.chunk_tokens = chunk_tokens
        self.repair_quotes = repair_quotes
        self.fallback = fallback
        self.fallback_quote_threshold = fallback_quote_threshold
        self.prompt_version = prompt_version  # "v3" = original prompt, "v4" = checklists + severity rules
        self.rules = rules                    # rule-based safety net merged into the review
        self.two_step = two_step              # checklist audit call first, then the review
        self.cache = cache                    # optional ResultCache: identical input -> identical saved review

    def settings(self, seed: int) -> dict:
        """Everything that changes the output; part of the cache key and recorded in meta."""
        from .cache import model_identity
        return {"model": model_identity(self.backend), "prompt_version": self.prompt_version, "rules": self.rules,
                "two_step": self.two_step, "temperature": self.temperature, "seed": seed,
                "constrained": self.constrained, "max_tokens": self.max_tokens, "chunk_tokens": self.chunk_tokens,
                "repair_quotes": self.repair_quotes,
                "fallback": model_identity(self.fallback) if self.fallback else None,
                "fallback_quote_threshold": self.fallback_quote_threshold}

    # -- one model call -------------------------------------------------------------------------
    def _call(self, backend: Backend, title: str, section_name: str, text: str, seed: int,
              constrained: bool, max_tokens: int | None = None) -> tuple[dict | None, dict]:
        system = prompts.system_prompt_v4(section_name) if self.prompt_version == "v4" else prompts.SYSTEM_PROMPT
        user = prompts.USER_TEMPLATE.format(title=title, section_name=section_name, text=text)
        if getattr(self, "_audit", None):
            user += ("\n\nA first checklist pass flagged these possible problems (verify each against the text; keep "
                     "only real ones, add others you find):\n" + self._audit)
        messages = [{"role": "system", "content": system}, {"role": "user", "content": user}]
        r = backend.chat(messages, schema=JSON_SCHEMA if constrained else None, temperature=self.temperature,
                         seed=seed, max_tokens=max_tokens or self.max_tokens)
        review, status, err = parse_review(r.text)
        info = {"backend": backend.name, "constrained": constrained, "prompt_tokens": r.prompt_tokens,
                "completion_tokens": r.completion_tokens, "latency_s": round(r.latency_s, 2),
                "parse_status": status, "error": err, "raw_output": r.text if review is None else None,
                **r.raw}
        return review, info

    def _call_with_retry(self, backend, title, section_name, text, seed):
        attempts = []
        review, info = self._call(backend, title, section_name, text, seed, self.constrained)
        attempts.append(info)
        if review is None and info.get("finish_reason") == "length":
            # Output was cut off at the token limit: retry once with a 50% larger budget.
            review, info = self._call(backend, title, section_name, text, seed, self.constrained,
                                      max_tokens=int(self.max_tokens * 1.5))
            info["retry_reason"] = "truncated"
            attempts.append(info)
        if review is None and not self.constrained:
            # Fallback 1: same model, but force the JSON shape with grammar-constrained decoding.
            review, info = self._call(backend, title, section_name, text, seed, True)
            attempts.append(info)
        return review, attempts

    # -- public API -----------------------------------------------------------------------------
    def analyze(self, text: str, *, title: str = "Unknown", section_name: str = "Unknown",
                seed: int = 0) -> dict[str, Any]:
        if self.cache is None:
            return self._analyze(text, title=title, section_name=section_name, seed=seed)
        from .cache import cache_key
        key = cache_key(text, title, section_name, self.settings(seed))
        hit = self.cache.get(key)
        if hit is not None:
            hit["meta"]["cached"] = True
            return hit
        out = self._analyze(text, title=title, section_name=section_name, seed=seed)
        out["meta"]["cache_key"] = key
        if out["ok"]:
            self.cache.put(key, out)
        out["meta"]["cached"] = False
        return out

    def _analyze(self, text: str, *, title: str, section_name: str, seed: int) -> dict[str, Any]:
        n_tokens = estimate_tokens(self.backend, text)
        chunks = [text] if n_tokens <= self.chunk_tokens else split_into_chunks(self.backend, text,
                                                                                 self.chunk_tokens)
        attempts: list[dict] = []
        partials = []
        for ch in chunks:
            self._audit = self._checklist_audit(title, section_name, ch, seed, attempts) if self.two_step else None
            rv, att = self._call_with_retry(self.backend, title, section_name, ch, seed)
            attempts += att
            if rv is not None:
                partials.append(rv)

        review = None
        if partials:
            review = partials[0] if len(partials) == 1 else self._merge(partials, title, section_name, seed, attempts)

        used_fallback = False
        qc = verify_review(review, text) if review else None
        needs_fallback = review is None or (
            self.fallback_quote_threshold is not None and qc and qc["accuracy"] is not None
            and qc["accuracy"] < self.fallback_quote_threshold)
        if needs_fallback and self.fallback is not None:
            # Fallback 2: escalate to a stronger (usually paid) model for this one section.
            rv, att = self._call_with_retry(self.fallback, title, section_name, text, seed)
            attempts += att
            if rv is not None:
                review, used_fallback = rv, True
                qc = verify_review(review, text)

        rule_stats = None
        if review and self.rules:
            from .rules import merge, run_rules
            review, rule_stats = merge(review, run_rules(text, section_name))

        repaired = 0
        if review and self.repair_quotes:
            review, repaired = self._repair(review, text)
            qc_after = verify_review(review, text)
        else:
            qc_after = None

        return {
            "review": review,
            "ok": review is not None,
            "quote_check": qc,
            "quote_check_after_repair": qc_after,
            "meta": {
                "model": self.backend.name,
                "prompt_version": self.prompt_version + ("+rules" if self.rules else "") + ("+2step" if self.two_step else ""),
                "rule_stats": rule_stats,
                "input_tokens_est": n_tokens, "n_chunks": len(chunks),
                "prompt_tokens": sum(a["prompt_tokens"] for a in attempts),
                "completion_tokens": sum(a["completion_tokens"] for a in attempts),
                "latency_s": round(sum(a["latency_s"] for a in attempts), 2),
                "n_calls": len(attempts), "used_fallback": used_fallback, "quotes_repaired": repaired,
                "settings": self.settings(seed), "cached": False,
                "attempts": attempts,
            },
        }

    def _checklist_audit(self, title, section_name, text, seed, attempts) -> str | None:
        """Two-step mode, step 1: ask the model which checklist items are missing/problematic."""
        schema = {"type": "object", "properties": {"findings": {"type": "array", "items": {
            "type": "object", "properties": {"item": {"type": "string"}, "status": {"type": "string",
                                                                                   "enum": ["missing", "problem"]},
                                             "quote": {"type": "string"}},
            "required": ["item", "status", "quote"], "additionalProperties": False}}},
            "required": ["findings"], "additionalProperties": False}
        msgs = [{"role": "system", "content": prompts.CHECKLIST_STEP_SYSTEM + "\n\n" +
                 prompts.SECTION_CHECKLISTS[prompts.section_type(section_name)]},
                {"role": "user", "content": prompts.USER_TEMPLATE.format(title=title, section_name=section_name, text=text)}]
        r = self.backend.chat(msgs, schema=schema, temperature=self.temperature, seed=seed, max_tokens=500)
        attempts.append({"backend": self.backend.name, "constrained": True, "prompt_tokens": r.prompt_tokens,
                         "completion_tokens": r.completion_tokens, "latency_s": round(r.latency_s, 2),
                         "parse_status": "checklist_step", "error": None, "raw_output": None})
        try:
            f = json.loads(r.text)["findings"][:6]
        except Exception:
            return None
        return "\n".join(f"- [{x['status']}] {x['item']}" + (f' (\"{x["quote"][:150]}\")' if x.get("quote") else "")
                         for x in f) or None

    def _merge(self, partials, title, section_name, seed, attempts):
        """Deterministic merge of chunk reviews (quotes untouched) + one small call for the overall summary."""
        def dedupe(items, k):
            out = []
            for it in items:
                if not any(_similar(it["point"], o["point"]) for o in out):
                    out.append(it)
            return out[:k]

        issues = [i for p in partials for i in p["issues"]]
        issues.sort(key=lambda i: 0 if i["severity"] == "major" else 1)
        merged = {
            "strengths": dedupe([s for p in partials for s in p["strengths"]], 4),
            "issues": dedupe(issues, 6),
            "suggested_improvements": [],
        }
        for p in partials:
            for s in p["suggested_improvements"]:
                if not any(_similar(s, o) for o in merged["suggested_improvements"]):
                    merged["suggested_improvements"].append(s)
        merged["suggested_improvements"] = merged["suggested_improvements"][:5]
        summaries = "\n".join(f"Part {i + 1}: {p['summary']}" for i, p in enumerate(partials))
        msgs = [{"role": "system", "content": "Combine these part summaries of one paper section into a single "
                                              "neutral 2-4 sentence summary. Return JSON {\"summary\": \"...\"}."},
                {"role": "user", "content": f"Paper: {title}\nSection: {section_name}\n{summaries}"}]
        r = self.backend.chat(msgs, schema=SUMMARY_SCHEMA, temperature=self.temperature, seed=seed, max_tokens=250)
        attempts.append({"backend": self.backend.name, "constrained": True, "prompt_tokens": r.prompt_tokens,
                         "completion_tokens": r.completion_tokens, "latency_s": round(r.latency_s, 2),
                         "parse_status": "merge", "error": None, "raw_output": None})
        try:
            merged["summary"] = json.loads(r.text)["summary"]
        except Exception:
            merged["summary"] = " ".join(p["summary"] for p in partials)
        return merged

    def _repair(self, review, text):
        n = 0
        for kind in ("strengths", "issues"):
            for item in review[kind]:
                if check_quote(item["quote"], text)["status"] == "near_miss":
                    fixed = snap_quote(item["quote"], text)
                    if fixed:
                        item["quote_original"] = item["quote"]
                        item["quote"] = fixed
                        n += 1
        return review, n


def _similar(a: str, b: str, thr: float = 75.0) -> bool:
    from rapidfuzz import fuzz
    return fuzz.token_set_ratio(a.lower(), b.lower()) >= thr
