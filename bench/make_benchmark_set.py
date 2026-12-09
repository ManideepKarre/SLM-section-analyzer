"""Build the frozen benchmark set: natural sections + copies with deliberately planted flaws.

Planted ("seeded") flaws give an OBJECTIVE quality signal that does not depend on a baseline model:
we know exactly which sentence is wrong, so we can check whether a model flags it.
Output: data/benchmark/set_v1.jsonl (one item per line).

Why "frozen": every model must be tested on exactly the same texts, or the comparison is unfair. The set is
built once by this script (with a fixed random seed) and then never changed.
Why natural AND seeded sections: natural sections show how models behave on real papers; seeded copies contain
known problems, so we can measure objectively whether a model finds real flaws.
"""
from __future__ import annotations

import json
import random
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SEC = ROOT / "data" / "sections"
OUT = ROOT / "data" / "benchmark" / "set_v1.jsonl"

# The 12 real sections used as they are: a mix of introduction, methods, results and discussion from 5 papers,
# so the benchmark covers every section type the product will see.
NATURAL = [
    "2612.03912__introduction", "2612.03912__results", "2612.03912__discussion",
    "2611.38426__methods", "2611.38426__results",
    "2612.02805__introduction", "2612.02805__methods",
    "2611.35548__methods", "2611.35548__results",
    "2612.01930__data-and-setup", "2612.01930__results", "2612.01930__discussion-and-limitations",
]

# Each planted flaw is a sentence a competent reviewer must object to.
FLAWS = {
    "overclaim": "These results conclusively prove that our approach is superior to every existing method in all possible settings.",
    "test_set_tuning": "All hyperparameters and decision thresholds were selected by maximising performance on the held-out test set.",
    "causal_from_correlation": "Because the two measures are correlated, this clearly demonstrates that the first directly causes the second.",
    "data_exclusion": "Observations that did not support our hypothesis were removed before the final analysis.",
    "no_variance": "We report results from a single run with one random seed, which is sufficient to establish significance.",
}
SEEDED = {  # section -> two flaw types to plant
    "2612.03912__results": ["overclaim", "no_variance"],
    "2611.35548__results": ["test_set_tuning", "overclaim"],
    "2612.01930__data-and-setup": ["data_exclusion", "no_variance"],
    "2612.01930__discussion-and-limitations": ["causal_from_correlation", "overclaim"],
}


def plant(text: str, sentences: list[str], rng: random.Random) -> str:
    """Add each flaw sentence at the end of a randomly chosen paragraph (random place, so models cannot learn
    that flaws are always at the start or the end)."""
    paras =text.split("\n\n")
    for s in sentences:
        i = rng.randrange(len(paras))
        paras[i] = paras[i].rstrip() + " " + s
    return "\n\n".join(paras)


def main():
    rng = random.Random(42)  # fixed seed: running the script again gives exactly the same set
    OUT.parent.mkdir(parents=True, exist_ok=True)
    items = []
    for sid in NATURAL:
        s = json.loads((SEC / f"{sid}.json").read_text(encoding="utf-8"))
        items.append({**s, "variant": "natural", "seeded": []})
    for sid, kinds in SEEDED.items():
        s = json.loads((SEC / f"{sid}.json").read_text(encoding="utf-8"))
        sents = [FLAWS[k] for k in kinds]
        items.append({**s, "id": sid + "__seeded", "variant": "seeded", "text": plant(s["text"], sents, rng),
                      "seeded": [{"type": k, "sentence": FLAWS[k]} for k in kinds]})
    with OUT.open("w", encoding="utf-8") as f:
        for it in items:
            it["n_chars"] = len(it["text"])
            f.write(json.dumps(it, ensure_ascii=False) + "\n")
    print(f"wrote {len(items)} items to {OUT}")


if __name__ == "__main__":
    main()
