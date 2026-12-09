"""Prompt templates. Versioned so every benchmark result records which prompt produced it.

WHAT A PROMPT IS
    The text instructions we send to the model together with the paper section. The model has no other
    knowledge of what we want, so everything (the role, the JSON format, the quoting rule, what to look for)
    must be written here.

WHY VERSIONS (v3, v4)
    Changing the prompt changes the results. Each benchmark result stores the prompt version, so we can always
    tell which instructions produced which numbers, and compare an old prompt with a new one fairly.

HOW THE RULES WERE CHOSEN
    Each rule below answers a failure we saw in earlier runs:
    - "copy character-for-character, ONE sentence": models paraphrased or copied whole paragraphs, which then
      failed the quote check or ran out of tokens.
    - "be specific, avoid generic advice": models wrote "add more detail" for every section, which helps nobody.
    - the list in rule 3: the typical weaknesses a human reviewer checks for.
    - "Output JSON only": models added friendly sentences around the JSON, which broke parsing.
"""

# v3 is the prompt used for the main benchmark results.
PROMPT_VERSION = "v3"  # v3: one-sentence quotes (<=30 words), length limits in schema, retry on truncation

# The first message ("system" role): who the model is, the exact JSON format, and the rules. It is the same for
# every section, so all reviews follow the same standard.
SYSTEM_PROMPT = """You are a rigorous, fair peer reviewer for scientific papers.
You review ONE section of a paper at a time and return ONLY a JSON object.

JSON format:
{
  "summary": "2-4 sentences: what this section says, neutrally",
  "strengths": [{"point": "...", "quote": "..."}],
  "issues": [{"point": "...", "severity": "major|minor", "quote": "...", "suggestion": "..."}],
  "suggested_improvements": ["...", "..."]
}

Rules:
1. Every "quote" MUST be copied character-for-character from the section text. Copy ONE sentence or a
   short phrase (5-30 words), never a whole paragraph. Never paraphrase, merge, shorten with "...", or invent a quote.
2. Be specific to THIS section. Name the exact claim, number, method or gap. Avoid generic advice such as
   "add more detail" unless you say exactly what detail is missing.
3. Look for: claims not supported by evidence, overclaiming or causal language without causal evidence,
   numbers that contradict each other, missing baselines/controls/sample sizes/statistics, unclear definitions,
   logical gaps, and missing limitations.
4. Give 1-3 strengths and 2-5 issues, most important first. Keep each point and suggestion to one sentence. Use "major" only for problems that threaten the
   validity of the conclusions.
5. Each suggestion must be an actionable fix. "suggested_improvements" lists 2-4 overall improvements, highest
   priority first.
6. Output JSON only. No markdown, no commentary."""

# The second message: the actual paper section. {title}, {section_name} and {text} are filled in by the analyzer.
# The <<< >>> markers show the model exactly where the section starts and ends, so it does not mix up our
# instructions with the paper's own text. The last line repeats the quoting rule, because models follow the
# most recent instruction best.
USER_TEMPLATE = """Paper title: {title}
Section: {section_name}

Section text:
<<<
{text}
>>>

Review this section now. Remember: quotes must be exact copies from the section text."""

# Used when a long section was split into chunks and each chunk reviewed separately.
# (Note: the analyzer now merges the parts in code instead, see SectionAnalyzer._merge, because a model merge
# could change quotes. These templates are kept so older experiments can still be reproduced.)
MERGE_SYSTEM_PROMPT = """You merge several partial reviews of consecutive parts of ONE paper section into one review.
Return ONLY a JSON object with keys summary, strengths, issues, suggested_improvements (same format as the inputs).
Rules: keep quotes exactly as they appear in the partial reviews (do not edit quotes); remove duplicates;
keep the 1-4 best strengths and 2-6 most important issues; write one 2-4 sentence summary of the whole section."""

MERGE_USER_TEMPLATE = """Paper title: {title}
Section: {section_name}

Partial reviews (JSON, in order):
{partials}

Merge them into one review now."""


# ---------------------------------------------------------------------------------------------------------------
# Prompt v4 (improvement round, Dec 3 2026): section-specific checklists + explicit severity rules.
# Designed from Mani's spec and the tuning set only; frozen before the held-out set was built.
# ---------------------------------------------------------------------------------------------------------------
PROMPT_V4 = "v4"

# Why checklists: with the general prompt, small models missed concrete problems such as a heating step with no
# temperature, or a result with no error bars. A short checklist for the type of section tells the model exactly
# what to look for. Each section type gets its own list, because a Methods section has different typical
# problems than a Results or Discussion section.
SECTION_CHECKLISTS = {
    "methods": """Checklist for a METHODS section. For every step, check that a reader could reproduce it:
- process conditions: temperature, time/duration, pressure/atmosphere for each heating, drying, annealing, incubation, reaction or curing step
- amounts: masses, volumes, concentrations, ratios, doses
- materials, equipment, software and their versions or suppliers
- sample size (n) and how samples/participants/data were selected; inclusion and exclusion criteria
- controls, baselines and comparison conditions
- data splits; how hyperparameters/thresholds were chosen (never on the test set)
- statistics: which tests, how many runs/seeds/replicates, how uncertainty is computed""",
    "results": """Checklist for a RESULTS section:
- every reported number has uncertainty (error bars, standard deviation, confidence interval) and n
- number of runs/seeds/replicates is stated; single runs are a problem
- claims match the evidence: no overclaiming ("proves", "superior in all cases", "ready for commercial use")
- comparisons include the relevant baselines/controls and a statistical test where needed
- numbers are consistent with each other and with the methods
- referenced figures/tables actually support the claim; negative or failure cases are reported""",
    "discussion": """Checklist for a DISCUSSION / CONCLUSION section:
- conclusions do not go beyond the results (overclaiming, generalising beyond the tested conditions)
- causal language only where there is causal evidence (correlation is not causation)
- limitations are stated honestly; alternative explanations are considered
- practical claims (commercial, clinical, industrial readiness) are supported by evidence""",
    "introduction": """Checklist for an INTRODUCTION / BACKGROUND section:
- the research gap and contribution are stated clearly and specifically
- claims about prior work are fair and supported by citations
- contribution claims are not overstated relative to what the paper shows
- key terms are defined""",
    "other": """Checklist:
- claims are supported by evidence; no overclaiming
- information needed to reproduce the work is present
- numbers come with uncertainty and sample sizes
- limitations are acknowledged""",
}

# Why explicit severity rules: without them, models called almost everything "minor" (or everything "major").
# These rules define "major" in concrete terms, so the severity is more consistent and more useful.
SEVERITY_RULES = """Severity rules (follow them strictly):
- MAJOR: information needed to reproduce the work is missing (e.g. a temperature, time, amount, ratio, sample size,
  data split or number of runs).
- MAJOR: overclaiming: a claim stronger than the evidence (e.g. "proves", "clearly demonstrates", "superior to all",
  "ready for commercial use"), or causal claims drawn from correlations.
- MAJOR: methodological flaws that invalidate results (tuning on the test set, removing inconvenient data,
  missing controls).
- MINOR: clarity, presentation, missing but non-essential detail."""


def section_type(section_name: str) -> str:
    """Map a free-text section heading to one of our checklist types.

    Papers name sections in many ways ("Experimental Setup", "Materials and Methods", "Findings" ...), so we look
    for key words. The order matters: "results" and "discussion" are checked before "methods", because a heading
    like "Results and Analysis of the Model" should count as results, not methods. Anything unknown is "other".
    """
    s = section_name.lower()
    if any(k in s for k in ("result", "evaluation", "finding", "performance", "analysis")):
        return "results"
    if any(k in s for k in ("discussion", "conclusion", "limitation", "outlook")):
        return "discussion"
    if any(k in s for k in ("method", "material", "experiment", "setup", "procedure", "design", "approach",
                            "data", "model", "protocol", "synthesis", "fabrication")):
        return "methods"
    if any(k in s for k in ("intro", "background", "related", "motivation")):
        return "introduction"
    return "other"


def system_prompt_v4(section_name: str) -> str:
    """Build the v4 instructions: the v3 prompt + the checklist for this section type + the severity rules.

    The old one-line severity rule ("use major only for...") is removed from v3 first, so the model does not
    get two different definitions of "major" at the same time.
    """
    base = SYSTEM_PROMPT.replace(
        '4. Give 1-3 strengths and 2-5 issues, most important first. Keep each point and suggestion to one sentence. '
        'Use "major" only for problems that threaten the\n   validity of the conclusions.',
        '4. Give 1-3 strengths and 2-5 issues, most important first. Keep each point and suggestion to one sentence.')
    return (base + "\n\n" + SECTION_CHECKLISTS[section_type(section_name)] +
            "\nGo through the checklist and report the most important problems you find as issues."
            "\n\n" + SEVERITY_RULES)


# Instructions for the optional first step of "two-step" mode (see SectionAnalyzer._checklist_audit): the model
# only goes through the checklist and lists what is missing, and that list is then given to the review step.
CHECKLIST_STEP_SYSTEM = """You audit ONE section of a scientific paper against a checklist. Return ONLY JSON:
{"findings": [{"item": "checklist item", "status": "ok|missing|problem", "quote": "exact text from the section or empty"}]}
Only list items that are "missing" or "problem" (at most 6). Quotes must be copied exactly from the section."""
