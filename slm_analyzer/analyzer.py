"""The section analyzer: the heart of the project.

WHAT THIS FILE DOES
    It takes one section of a research paper (for example the Methods) and turns it into a structured review:
    a summary, strengths, issues (each with a severity) and suggested improvements. Every strength and issue
    carries a quote copied from the paper, and the code checks that the quote really is in the paper.

THE STEPS, IN ORDER
    1. Build the prompt (instructions + the section text) and send it to the model (`_call`).
    2. Read the model's answer as JSON and check it has the right shape (`parse_review`).
    3. If the answer was cut off or broken, try again in a safer way (`_call_with_retry`).
    4. If the section is too long for the model, split it into parts, review each part and merge (`_merge`).
    5. Check every quote against the paper text (`verify_review` in quotes.py).
    6. Optionally fix quotes that are almost right (`_repair`) or ask a stronger model (fallback).

WHY IT IS BUILT THIS WAY
    Small models make mistakes that big models rarely make: broken JSON, extra chatter, cut-off answers,
    slightly changed quotes. Each step above exists because we saw one of these failures in the benchmark.
    Every step that can fail is written into `meta` (the "logbook" of the run), so the benchmark can count
    failures honestly instead of hiding them.
"""
# `annotations` lets us write type hints like `dict | None` on older Python versions too.
from __future__ import annotations

import json  # reading the model's answer, which is JSON text
import re    # regular expressions: finding JSON inside messy text, splitting text into paragraphs/sentences
from typing import Any

# pydantic checks that the model's JSON has exactly the fields and types we expect (see schema.py).
from pydantic import ValidationError

from . import prompts                     # the instructions we give the model
from .backends import Backend             # the common interface to every model engine (llama.cpp, Ollama, OpenAI)
from .quotes import check_quote, snap_quote, verify_review  # quote checking and repair
from .schema import JSON_SCHEMA, SectionReview              # the exact shape a review must have

# A tiny JSON shape used only when we merge reviews of several parts: the model must return just {"summary": ...}.
# Giving the model a schema means it cannot answer in any other shape.
SUMMARY_SCHEMA = {"type": "object", "properties": {"summary": {"type": "string"}},
                  "required": ["summary"], "additionalProperties": False}


def parse_review(text: str) -> tuple[dict | None, str, str | None]:
    """Turn the model's raw text answer into a checked review.

    Returns three things: (review, status, error)
      - review: the review as a Python dict, or None if it could not be read
      - status: "ok" (clean JSON), "repaired" (we had to cut extra text away) or "invalid"
      - error:  a short explanation when it failed, so the benchmark can show why

    Why: small models often wrap the JSON in ```json fences, add a sentence before or after it, or (Qwen3)
    write a hidden <think>...</think> reasoning block first. Instead of throwing these answers away, we try to
    rescue the JSON object inside them, and we record that a rescue was needed.
    """
    status = "ok"
    try:
        # First try: the whole answer is valid JSON (this is what grammar-constrained decoding guarantees).
        obj = json.loads(text)
    except json.JSONDecodeError:
        # Second try: remove <think> blocks, then take everything from the first "{" to the last "}".
        # re.S makes "." also match line breaks, so a JSON object over many lines is found.
        cleaned = re.sub(r"<think>.*?</think>", "", text, flags=re.S)
        m = re.search(r"\{.*\}", cleaned, flags=re.S)
        if not m:
            return None, "invalid", "no JSON object found"
        try:
            obj = json.loads(m.group(0))
            status = "repaired"  # it worked, but only after cleaning: we note this honestly
        except json.JSONDecodeError as e:
            return None, "invalid", f"json error: {e}"
    try:
        # Valid JSON is not enough: it must also have the right fields (summary, strengths, issues, ...)
        # with the right types and limits. SectionReview (schema.py) checks all of that.
        review = SectionReview.model_validate(obj).model_dump()
    except ValidationError as e:
        # Keep only the first 300 characters of the error: enough to understand it, short enough for the logs.
        return None, "invalid", f"schema error: {str(e)[:300]}"
    return review, status, None


def estimate_tokens(backend: Backend, text: str) -> int:
    """How many tokens (word pieces) the text is for this model.

    Why: a model can only read a limited amount of text at once (its "context window"). We need the token count
    to decide whether a section must be split. If the engine can count exactly (llama.cpp can), we use that;
    otherwise we use the common rule of thumb that 1 token is about 4 characters of English text.
    """
    f = getattr(backend, "count_tokens", None)
    return f(text) if f else max(1, len(text) // 4)


def split_into_chunks(backend: Backend, text: str, max_tokens: int) -> list[str]:
    """Split a long section into parts of at most about `max_tokens` tokens each.

    How: we cut at paragraph breaks (empty lines) so each part stays readable and quotes are not cut in half.
    Only if one single paragraph is itself too long do we cut it further at sentence ends (. ! ?).
    Then we fill parts paragraph by paragraph until the next one would not fit, and start a new part.

    Why: very long sections (for example a 30,000-character Results) do not fit in a small model's memory on a
    laptop, and small models also get worse at following instructions when the input is very long.
    """
    # Paragraphs = blocks of text separated by at least one empty line.
    paras = [p.strip() for p in re.split(r"\n\s*\n", text) if p.strip()]
    units: list[str] = []
    for p in paras:
        if estimate_tokens(backend, p) > max_tokens:
            # A paragraph that is too long on its own: split it into sentences.
            # (?<=[.!?])\s+ means "a space that comes right after . ! or ?", so the punctuation stays.
            units.extend(s for s in re.split(r"(?<=[.!?])\s+", p) if s)
        else:
            units.append(p)
    # Now pack the units into chunks: `cur` is the chunk being filled, `cur_t` its token count.
    chunks, cur, cur_t = [], [], 0
    for u in units:
        t = estimate_tokens(backend, u)
        if cur and cur_t + t > max_tokens:
            # Adding this unit would make the chunk too big: close the current chunk and start a new one.
            chunks.append("\n\n".join(cur))
            cur, cur_t = [], 0
        cur.append(u)
        cur_t += t
    if cur:
        chunks.append("\n\n".join(cur))  # the last, partly filled chunk
    return chunks


class SectionAnalyzer:
    """Reviews paper sections with one model. Create it once, then call `analyze()` for each section.

    All the options are kept on the object so that the same settings are used for every section, which is
    important for a fair benchmark and for getting the same answer twice.
    """

    def __init__(self, backend: Backend, *, constrained: bool = True, temperature: float = 0.0,
                 max_tokens: int = 1600, chunk_tokens: int = 3000, repair_quotes: bool = False,
                 fallback: Backend | None = None, fallback_quote_threshold: float | None = None,
                 prompt_version: str = "v3", rules: bool = False, two_step: bool = False,
                 cache=None):
        # The model engine that writes the review (llama.cpp, Ollama, OpenAI ...). See backends.py.
        self.backend = backend
        # constrained=True: the engine is forced to produce JSON in our exact shape ("grammar-constrained
        # decoding"). This removed almost all broken-JSON failures in the benchmark, so it is on by default.
        self.constrained = constrained
        # temperature 0 = always pick the most likely next word, so the same input gives the same review.
        # Scivalon wants repeatable reviews, so 0 is the default.
        self.temperature = temperature
        # The longest answer we allow (in tokens). 1600 fits a full review; larger only makes slow models slower.
        self.max_tokens = max_tokens
        # Sections longer than this many tokens are split into parts (see split_into_chunks). 3000 keeps the
        # prompt well inside the 8192-token window we give the model, with room left for the answer.
        self.chunk_tokens = chunk_tokens
        # repair_quotes=True: when a quote is almost but not exactly in the paper (a changed comma, a different
        # hyphen), replace it with the real text from the paper. See _repair below.
        self.repair_quotes = repair_quotes
        # An optional second, stronger model (usually GPT-4o mini) used only when the small model fails.
        self.fallback = fallback
        # If set (for example 0.8), also use the fallback when fewer than this share of quotes are correct.
        self.fallback_quote_threshold = fallback_quote_threshold
        self.prompt_version = prompt_version  # "v3" = original prompt, "v4" = checklists + severity rules
        self.rules = rules                    # rule-based safety net merged into the review (see rules.py)
        self.two_step = two_step              # checklist audit call first, then the review
        self.cache = cache                    # optional ResultCache: identical input -> identical saved review

    def settings(self, seed: int) -> dict:
        """Everything that changes the output; part of the cache key and recorded in meta.

        Why: if any of these change, the review may change, so a saved (cached) review must not be reused.
        Writing them into meta also means every result says exactly how it was made.
        """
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
        """Ask the model once and read its answer. Returns (review or None, info about this call)."""
        # The "system" message holds the reviewer instructions; v4 adds a checklist for this section type.
        system = prompts.system_prompt_v4(section_name) if self.prompt_version == "v4" else prompts.SYSTEM_PROMPT
        # The "user" message holds the paper title, the section name and the section text itself.
        user = prompts.USER_TEMPLATE.format(title=title, section_name=section_name, text=text)
        if getattr(self, "_audit", None):
            # Two-step mode only: add the problems found by the first checklist pass, so the model checks them.
            user += ("\n\nA first checklist pass flagged these possible problems (verify each against the text; keep "
                     "only real ones, add others you find):\n" + self._audit)
        messages = [{"role": "system", "content": system}, {"role": "user", "content": user}]
        r = backend.chat(messages, schema=JSON_SCHEMA if constrained else None, temperature=self.temperature,
                         seed=seed, max_tokens=max_tokens or self.max_tokens)
        review, status, err = parse_review(r.text)
        # Record what happened in this call. The raw text is kept only when parsing failed, so we can look at
        # the broken answer later (keeping it for every call would make the result files very large).
        info = {"backend": backend.name, "constrained": constrained, "prompt_tokens": r.prompt_tokens,
                "completion_tokens": r.completion_tokens, "latency_s": round(r.latency_s, 2),
                "parse_status": status, "error": err, "raw_output": r.text if review is None else None,
                **r.raw}
        return review, info

    def _call_with_retry(self, backend, title, section_name, text, seed):
        """Call the model, and if the answer is unusable, try again in the way most likely to fix it.

        Why each retry exists:
          - "length": the answer hit the token limit and was cut off mid-JSON. Giving 50% more room fixes it.
          - not constrained: free-text mode produced broken JSON. Forcing the JSON shape fixes it.
        Every attempt is kept in the list, so the benchmark sees how many calls a review really cost.
        """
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
        """Review one section. This is the function the web service, the command line and the benchmark call.

        With a cache: if exactly this text was already reviewed with exactly these settings, return the saved
        review instead of running the model again. Why: it makes repeated requests instant and guarantees the
        same answer for the same input, which is what Scivalon asked for.
        """
        if self.cache is None:
            return self._analyze(text, title=title, section_name=section_name, seed=seed)
        from .cache import cache_key
        key = cache_key(text, title, section_name, self.settings(seed))
        hit = self.cache.get(key)
        if hit is not None:
            hit["meta"]["cached"] = True  # say clearly that this answer came from the cache
            return hit
        out = self._analyze(text, title=title, section_name=section_name, seed=seed)
        out["meta"]["cache_key"] = key
        if out["ok"]:
            # Only good reviews are saved. A failed run must not be "remembered", so the next try runs again.
            self.cache.put(key, out)
        out["meta"]["cached"] = False
        return out

    def _analyze(self, text: str, *, title: str, section_name: str, seed: int) -> dict[str, Any]:
        """The real work behind analyze(), without the cache."""
        # Step 1: is the section short enough to send in one piece? If not, split it.
        n_tokens = estimate_tokens(self.backend, text)
        chunks = [text] if n_tokens <= self.chunk_tokens else split_into_chunks(self.backend, text,
                                                                                 self.chunk_tokens)
        attempts: list[dict] = []
        partials = []  # one review per chunk
        for ch in chunks:
            # Two-step mode: a quick checklist pass first, whose findings are added to the review prompt.
            self._audit = self._checklist_audit(title, section_name, ch, seed, attempts) if self.two_step else None
            rv, att = self._call_with_retry(self.backend, title, section_name, ch, seed)
            attempts += att
            if rv is not None:
                partials.append(rv)

        # Step 2: one chunk -> its review is the answer; several chunks -> merge them into one review.
        review = None
        if partials:
            review = partials[0] if len(partials) == 1 else self._merge(partials, title, section_name, seed, attempts)

        # Step 3: check the quotes, and decide whether the stronger fallback model is needed.
        used_fallback = False
        qc = verify_review(review, text) if review else None
        needs_fallback = review is None or (
            self.fallback_quote_threshold is not None and qc and qc["accuracy"] is not None
            and qc["accuracy"] < self.fallback_quote_threshold)
        if needs_fallback and self.fallback is not None:
            # Fallback 2: escalate to a stronger (usually paid) model for this one section.
            # Why only then: it keeps the cost near zero for the many sections the small model handles well.
            rv, att = self._call_with_retry(self.fallback, title, section_name, text, seed)
            attempts += att
            if rv is not None:
                review, used_fallback = rv, True
                qc = verify_review(review, text)

        # Step 4 (optional): add issues found by simple fixed rules (for example "no sample size given").
        rule_stats = None
        if review and self.rules:
            from .rules import merge, run_rules
            review, rule_stats = merge(review, run_rules(text, section_name))

        # Step 5 (optional): replace almost-correct quotes with the exact text from the paper.
        # The quote check is done both before (qc) and after (qc_after) repair, so the benchmark can report
        # the model's own accuracy and the accuracy the user finally sees, separately and honestly.
        repaired = 0
        if review and self.repair_quotes:
            review, repaired = self._repair(review, text)
            qc_after = verify_review(review, text)
        else:
            qc_after = None

        # The result: the review plus a full record (meta) of how it was made, what it cost and how long it took.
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
                # Totals over all calls (retries, merge call, fallback), because together they are the real cost.
                "prompt_tokens": sum(a["prompt_tokens"] for a in attempts),
                "completion_tokens": sum(a["completion_tokens"] for a in attempts),
                "latency_s": round(sum(a["latency_s"] for a in attempts), 2),
                "n_calls": len(attempts), "used_fallback": used_fallback, "quotes_repaired": repaired,
                "settings": self.settings(seed), "cached": False,
                "attempts": attempts,
            },
        }

    def _checklist_audit(self, title, section_name, text, seed, attempts) -> str | None:
        """Two-step mode, step 1: ask the model which checklist items are missing/problematic.

        Why: in the benchmark small models missed hidden problems (for example no control group). Asking first,
        with a short checklist for this section type, and then passing the answer into the review prompt was
        one of the improvement attempts. Its result is a short bullet list of text, or None if it failed.
        """
        # The answer must be {"findings": [{"item": ..., "status": "missing" or "problem", "quote": ...}]}.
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
            f = json.loads(r.text)["findings"][:6]  # at most 6, so the review prompt does not get too long
        except Exception:
            return None  # the audit is only a helper: if it fails, the review still runs without it
        return "\n".join(f"- [{x['status']}] {x['item']}" + (f' (\"{x["quote"][:150]}\")' if x.get("quote") else "")
                         for x in f) or None

    def _merge(self, partials, title, section_name, seed, attempts):
        """Deterministic merge of chunk reviews (quotes untouched) + one small call for the overall summary.

        How: strengths, issues and suggestions from all parts are put together, near-duplicates are removed,
        major issues are put first, and each list is cut to the same maximum length as a normal review.
        Only the summary needs the model again, because several part summaries must become one text.

        Why not let the model merge everything: the model could change or invent quotes while merging. Doing
        it in code keeps every quote exactly as it was checked.
        """
        def dedupe(items, k):
            # Keep an item only if it is not very similar to one we already kept; then keep at most k items.
            out = []
            for it in items:
                if not any(_similar(it["point"], o["point"]) for o in out):
                    out.append(it)
            return out[:k]

        issues = [i for p in partials for i in p["issues"]]
        issues.sort(key=lambda i: 0 if i["severity"] == "major" else 1)  # major issues first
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
            # If the summary call fails, simply join the part summaries: a longer summary is better than none.
            merged["summary"] = " ".join(p["summary"] for p in partials)
        return merged

    def _repair(self, review, text):
        """Replace "near miss" quotes with the exact matching text from the paper. Returns (review, how many fixed).

        Why: small models often copy a sentence almost exactly but change a hyphen, a space or a symbol. The
        point is still right, so instead of marking it wrong we swap in the real sentence. The original quote is
        kept in `quote_original`, so nothing is hidden. Quotes that are not even close are left alone.
        """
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
    """True if two texts say nearly the same thing (used to drop duplicate points when merging parts).

    token_set_ratio compares the sets of words and ignores word order, so "missing control group" and
    "the control group is missing" count as similar. 75 out of 100 was chosen as a threshold that removes real
    duplicates without merging different points.
    """
    from rapidfuzz import fuzz
    return fuzz.token_set_ratio(a.lower(), b.lower()) >= thr
