"""Held-out evaluation set for the improvement round (built AFTER prompt v4 + rules were frozen in commit 27c16e7).

Rules for honesty:
- Sections come from 2 papers never used during development (arXiv 2611.35482, 2611.27058).
- Planted flaws use NEW wording and NEW flaw types (including deletions of process parameters), written
  without checking them against the rule patterns. Nothing in the analyzer is changed after this set exists,
  except logged bug fixes.
Output: data/benchmark/heldout_v1.jsonl

Why a held-out set: if you improve a system while looking at a test set, you end up fitting that test set, and
the improvement looks bigger than it really is. A set that did not exist while the improvement was being made
is the fair test. That is the same reason exams use questions the students have not seen.
Two kinds of planted flaws: insertions (a bad sentence is added) and deletions (an important number, such as a
growth rate, is removed from an existing sentence). Deletions are harder, because nothing "wrong" is visible;
the reviewer must notice that something is missing.
"""
from __future__ import annotations

import json
import random
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SEC = ROOT / "data" / "sections"
OUT = ROOT / "data" / "benchmark" / "heldout_v1.jsonl"

NATURAL = ["2611.35482__methods", "2611.35482__conclusion", "2611.27058__discussion"]

# Deletions: (original substring, replacement, flaw type). The detection target is the modified sentence.
DELETIONS = {
    "2611.35482__methods": [
        ("Then the growth process was driven by lowering the crucible at a rate of 0.8 mm/h in the gradient zone.",
         "Then the growth process was driven by lowering the crucible in the gradient zone.", "missing_growth_rate"),
        ("At last, the as-grown crystal was cooled to room temperature at a rate of 50~60 {}^{\\circ}\\mathrm{C} /h.",
         "At last, the as-grown crystal was cooled to room temperature.", "missing_cooling_rate"),
    ],
}
# Insertions: new wording, new types.
INSERTIONS = {
    "2611.27058__results": [
        ("deployment_overclaim", "Our pipeline can therefore be used in drug discovery programmes without any further "
                                 "experimental validation."),
        ("unsupported_significance", "This improvement over ipTM was highly significant."),
    ],
    "2611.27058__methods": [
        ("exclusion_vague", "Systems for which the models disagreed strongly with the reference were left out of the "
                            "final benchmark."),
        ("eval_tuning", "The confidence cutoff was fixed at the value that gave the best accuracy on the evaluation "
                        "systems reported below."),
    ],
}


def main():
    rng = random.Random(2026)
    items = []
    for sid in NATURAL:
        s = json.loads((SEC / f"{sid}.json").read_text(encoding="utf-8"))
        items.append({**s, "variant": "natural", "seeded": [], "split": "heldout"})
    for sid, dels in DELETIONS.items():
        s = json.loads((SEC / f"{sid}.json").read_text(encoding="utf-8"))
        text, seeded = s["text"], []
        for old, new, kind in dels:
            # Stop with an error if the sentence is not found, instead of silently planting nothing.
            assert old in text, (sid, old)
            text = text.replace(old, new)
            seeded.append({"type": kind, "sentence": new, "how": "deletion"})
        items.append({**s, "id": sid + "__seeded", "variant": "seeded", "text": text, "seeded": seeded, "split": "heldout"})
    for sid, ins in INSERTIONS.items():
        s = json.loads((SEC / f"{sid}.json").read_text(encoding="utf-8"))
        paras = s["text"].split("\n\n")
        for kind, sent in ins:
            i = rng.randrange(len(paras))
            paras[i] = paras[i].rstrip() + " " + sent
        items.append({**s, "id": sid + "__seeded", "variant": "seeded", "text": "\n\n".join(paras), "split": "heldout",
                      "seeded": [{"type": k, "sentence": t, "how": "insertion"} for k, t in ins]})
    OUT.write_text("".join(json.dumps({**it, "n_chars": len(it["text"])}, ensure_ascii=False) + "\n" for it in items),
                   encoding="utf-8")
    print(f"wrote {len(items)} held-out items -> {OUT}")
    for it in items:
        print(" ", it["id"], len(it["text"]), [f["type"] for f in it["seeded"]])


if __name__ == "__main__":
    main()
