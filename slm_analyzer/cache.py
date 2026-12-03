"""Result cache: the same input always returns the identical saved review.

Key = SHA-256 over the section text, title, section name, model identity (backend name + model file name and
size), prompt version and every setting that changes the output (temperature, seed, grammar on/off, token
limits, chunk size, rules, two-step, quote repair, fallback). One JSON file per key in the cache directory.
Only successful reviews are cached, so a failure is retried next time instead of being frozen in.
"""
from __future__ import annotations

import hashlib
import json
import os
import tempfile
from pathlib import Path

CACHE_FORMAT = 1


def model_identity(backend) -> str:
    path = getattr(backend, "model_path", None)
    if path and os.path.exists(path):
        return f"{backend.name}|{Path(path).name}|{os.path.getsize(path)}"
    return backend.name


def cache_key(text: str, title: str, section_name: str, settings: dict) -> str:
    blob = json.dumps({"v": CACHE_FORMAT, "text": text, "title": title, "section_name": section_name,
                       "settings": settings}, sort_keys=True, ensure_ascii=False)
    return hashlib.sha256(blob.encode("utf-8")).hexdigest()


class ResultCache:
    def __init__(self, directory: str | os.PathLike = "cache"):
        self.dir = Path(directory)

    def get(self, key: str) -> dict | None:
        p = self.dir / f"{key}.json"
        if not p.exists():
            return None
        try:
            return json.loads(p.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            return None  # a damaged file is treated as a miss and overwritten

    def put(self, key: str, result: dict) -> None:
        self.dir.mkdir(parents=True, exist_ok=True)
        # write to a temp file then rename, so a crash never leaves a half-written entry
        fd, tmp = tempfile.mkstemp(dir=self.dir, suffix=".tmp")
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(result, f, ensure_ascii=False)
        os.replace(tmp, self.dir / f"{key}.json")
