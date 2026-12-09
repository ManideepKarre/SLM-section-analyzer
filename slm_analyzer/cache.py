"""Result cache: the same input always returns the identical saved review.

Key = SHA-256 over the section text, title, section name, model identity (backend name + model file name and
size), prompt version and every setting that changes the output (temperature, seed, grammar on/off, token
limits, chunk size, rules, two-step, quote repair, fallback). One JSON file per key in the cache directory.
Only successful reviews are cached, so a failure is retried next time instead of being frozen in.

WHY A CACHE
    Scivalon asked for consistent reviews: the same section should always get the same review. Temperature 0
    already makes the model nearly deterministic, but tiny numeric differences between machines can still change
    a word. With the cache, a section that was reviewed once is answered from the saved file, so it is exactly
    identical every time, and it comes back instantly instead of after minutes on a CPU.

WHAT SHA-256 IS
    A function that turns any text into a fixed 64-character "fingerprint". Changing even one character of the
    input gives a completely different fingerprint, so a different section or a different setting can never
    accidentally get someone else's saved review.
"""
from __future__ import annotations

import hashlib
import json
import os
import tempfile
from pathlib import Path

# Bump this number if the format of saved results ever changes: all old entries then stop matching and
# are made again, instead of being read in a format the code no longer expects.
CACHE_FORMAT = 1


def model_identity(backend) -> str:
    """A short text that identifies exactly which model produced a review.

    For a local model file we add the file name and its size in bytes, so if the file is swapped for another
    version (even one with the same name), old cached reviews no longer match.
    """
    path = getattr(backend, "model_path", None)
    if path and os.path.exists(path):
        return f"{backend.name}|{Path(path).name}|{os.path.getsize(path)}"
    return backend.name


def cache_key(text: str, title: str, section_name: str, settings: dict) -> str:
    """Fingerprint of everything that can change the review (see the explanation at the top of the file).

    sort_keys=True puts the settings in a fixed order, so the same settings always give the same text and
    therefore the same key.
    """
    blob = json.dumps({"v": CACHE_FORMAT, "text": text, "title": title, "section_name": section_name,
                       "settings": settings}, sort_keys=True, ensure_ascii=False)
    return hashlib.sha256(blob.encode("utf-8")).hexdigest()


class ResultCache:
    """A folder of saved reviews, one file per key: <cache folder>/<key>.json."""

    def __init__(self, directory: str | os.PathLike = "cache"):
        self.dir = Path(directory)

    def get(self, key: str) -> dict | None:
        """Return the saved result for this key, or None if there is none (a "cache miss")."""
        p = self.dir / f"{key}.json"
        if not p.exists():
            return None
        try:
            return json.loads(p.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            return None  # a damaged file is treated as a miss and overwritten

    def put(self, key: str, result: dict) -> None:
        """Save a result under this key."""
        self.dir.mkdir(parents=True, exist_ok=True)
        # write to a temp file then rename, so a crash never leaves a half-written entry
        # (os.replace is "atomic": the file is either the old one or the complete new one, never half of it)
        fd, tmp = tempfile.mkstemp(dir=self.dir, suffix=".tmp")
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(result, f, ensure_ascii=False)
        os.replace(tmp, self.dir / f"{key}.json")
