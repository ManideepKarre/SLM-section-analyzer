"""Rule-based safety net that runs alongside the model (improvement round v4).

Cheap regular-expression checks for problems small models tend to miss. Each finding is an Issue with an
exact quote (a verbatim sentence or window from the section), so it passes the quote checker by construction.
The findings are merged into the model's review: if the model already raised the same sentence, the rule only
upgrades its severity (per the severity rules); otherwise the finding is added, marked source="rule".

Design notes (honest limits):
- High recall on obvious wording, but no understanding: it can flag legitimate uses ("we prove a theorem",
  a step whose temperature is given in another sentence). Each rule is capped per section to limit noise.
- Rules were written from the brief/spec and the tuning set BEFORE the held-out set existed. Some wording
  (e.g. "conclusively prove") also appears in the tuning set's planted flaws, so tuning-set recall is inflated
  by construction; the held-out set uses different wording.
"""
from __future__ import annotations

import re

from rapidfuzz import fuzz

from .prompts import section_type
from .quotes import normalize

MAX_QUOTE = 300

_SENT_SPLIT = re.compile(r"(?<=[.!?])\s+(?=[A-Z(\[])")

OVERCLAIM = re.compile(
    r"\b(proves?|proven|proof that|conclusive(ly)?|undoubtedly|unquestionabl[ey]|definitive(ly)?|"
    r"clearly (shows?|demonstrates?|establish(es)?|proves?)|guarantee[sd]?|"
    r"ready for (commercial|industrial|clinical|real-world|practical) (use|deployment|application)s?|"
    r"(superior|better) (to|than) (all|every|any)|in all (possible )?(settings|cases|conditions)|"
    r"revolutioni[sz]e|breakthrough|completely (solves?|eliminates?)|universally)\b", re.I)
THEORY = re.compile(r"\b(theorem|lemma|proposition|corollary|we prove that the|proof of)\b", re.I)
CAUSAL = re.compile(r"\b(caus(e|es|ed|al)|leads? to|results? in|drives?)\b", re.I)
CORREL = re.compile(r"\b(correlat\w*|associat\w*)\b", re.I)
SINGLE_RUN = re.compile(r"\b(a single (run|seed|trial|replicate|experiment)|one (random )?seed|only one run|"
                        r"single random seed|one replicate|without repetition)\b", re.I)
TEST_TUNING = re.compile(r"\b(tun\w*|select\w*|chos\w*|optimi[sz]\w*|calibrat\w*)\b[^.]{0,80}\b(on|using|with) "
                         r"(the )?(held-out )?test (set|data|split)\b", re.I)
EXCLUSION = re.compile(r"\b(removed|excluded|discarded|dropped)\b[^.]{0,120}\b(did not|didn't|failed to) "
                       r"(support|fit|agree|match)\b|\b(did not|didn't|failed to) (support|fit|agree with|match)\b"
                       r"[^.]{0,120}\b(were|was) (removed|excluded|discarded|dropped)\b", re.I)
PROCESS = re.compile(r"\b(anneal\w*|calcin\w*|sinter\w*|heated|heating|dried|drying|incubat\w*|stirred|stirring|"
                     r"centrifug\w*|reflux\w*|curing|baked|baking|sonicat\w*|pyroly[sz]\w*|quench\w*|"
                     r"hydrotherm\w*|annealed|evaporat\w*|polymeri[sz]\w*)\b", re.I)
TEMP = re.compile(r"(\d\s*°\s*[CFK]|\d\s*(°|deg|degrees)|\b\d+\s*K\b|\broom temperature\b|\bambient\b|"
                  r"\b\d+\s*(°C|C)\b)", re.I)
TIME = re.compile(r"\b\d+(\.\d+)?\s*(h|hr|hrs|hours?|min|mins|minutes?|s|sec|seconds?|days?|weeks?|overnight)\b|"
                  r"\bovernight\b", re.I)
RESULT_VERB = re.compile(r"\b(outperform\w*|improv\w*|increas\w*|decreas\w*|reduc\w*|higher|lower|better|"
                         r"achiev\w*|reach\w*|gain\w*)\b", re.I)
NUMBER = re.compile(r"\b\d+(\.\d+)?\s*(%|percent|points?|pp)?")
UNCERTAINTY = re.compile(r"(±|\\pm|\+/-|\bstd\b|standard deviation|standard error|\bs\.?d\.?\b|\bse\b|"
                         r"confidence interval|\bci\b|\[[-+]?\d|\bp\s*[<=>]|interval|error bars?|\biqr\b)", re.I)


def sentences(text: str) -> list[str]:
    out = []
    for para in re.split(r"\n\s*\n", text):
        out.extend(s.strip() for s in _SENT_SPLIT.split(para.strip()) if len(s.strip()) > 20)
    return out


def _quote(sent: str, m: re.Match | None = None) -> str:
    """Verbatim quote: the whole sentence, or a <=300-char window around the match."""
    if len(sent) <= MAX_QUOTE:
        return sent
    c = m.start() if m else 0
    start = max(0, min(c - 100, len(sent) - MAX_QUOTE))
    return sent[start:start + MAX_QUOTE].strip()


def run_rules(text: str, section_name: str) -> list[dict]:
    stype = section_type(section_name)
    found: list[dict] = []
    per_rule: dict[str, int] = {}

    def add(rule, sent, m, point, suggestion, severity, cap):
        if per_rule.get(rule, 0) >= cap:
            return
        per_rule[rule] = per_rule.get(rule, 0) + 1
        found.append({"point": point, "severity": severity, "quote": _quote(sent, m), "suggestion": suggestion,
                      "source": "rule", "rule": rule})

    for s in sentences(text):
        if (m := OVERCLAIM.search(s)) and not THEORY.search(s):
            add("overclaim", s, m, f"Overclaiming: '{m.group(0)}' states more than the evidence in this section supports.",
                "Tone the claim down to what was actually tested and state its conditions and limits.", "major", 2)
        if CORREL.search(s) and (m := CAUSAL.search(s)):
            add("causal", s, m, "Causal conclusion drawn from a correlation/association.",
                "Use associative language or add causal evidence (intervention, controls, causal analysis).", "major", 1)
        if m := SINGLE_RUN.search(s):
            add("single_run", s, m, "Results rest on a single run/seed, so variability is unknown.",
                "Repeat with several seeds/replicates and report mean and spread.", "major", 1)
        if m := TEST_TUNING.search(s):
            add("test_tuning", s, m, "Choices were tuned on the test set (data leakage); test results are optimistic.",
                "Tune on a separate validation split or with cross-validation; keep the test set untouched.", "major", 1)
        if m := EXCLUSION.search(s):
            add("exclusion", s, m, "Data were excluded because they did not fit the hypothesis.",
                "Report pre-registered, objective exclusion criteria and results with all data.", "major", 1)
        if stype == "methods" and (m := PROCESS.search(s)):
            miss = [w for w, rx in (("temperature", TEMP), ("time", TIME)) if not rx.search(s)]
            if miss:
                add("process_conditions", s, m,
                    f"Process step '{m.group(0)}' is missing its {' and '.join(miss)}, so it cannot be reproduced.",
                    f"State the {' and '.join(miss)} (and atmosphere if relevant) for this step.", "major", 2)
        if stype == "results" and RESULT_VERB.search(s) and NUMBER.search(s) and not UNCERTAINTY.search(s):
            if re.search(r"\d+\.\d+|\d+\s*%", s):
                add("no_uncertainty", s, RESULT_VERB.search(s),
                    "A quantitative result is reported without uncertainty (no error bars, SD or CI) or n.",
                    "Report the spread (SD/CI) and the number of runs or samples behind this number.", "minor", 1)
    return found


def merge(review: dict, findings: list[dict]) -> tuple[dict, dict]:
    """Merge rule findings into a model review. Returns (review, stats)."""
    stats = {"rule_findings": len(findings), "added": 0, "upgraded": 0, "already_present": 0}
    issues = review["issues"]
    for f in findings:
        nq = normalize(f["quote"])
        hit = None
        for iss in issues:
            q = normalize(iss.get("quote_original", iss["quote"]))
            if len(q) > 15 and (fuzz.partial_ratio(q, nq) >= 85):
                hit = iss
                break
        if hit is not None:
            if f["severity"] == "major" and hit["severity"] != "major":
                hit["severity"] = "major"
                hit["severity_upgraded_by"] = f["rule"]
                stats["upgraded"] += 1
            else:
                stats["already_present"] += 1
            continue
        issues.append(f)
        stats["added"] += 1
    issues.sort(key=lambda i: 0 if i["severity"] == "major" else 1)
    return review, stats
