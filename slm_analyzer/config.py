"""Load model definitions from configs/models.yaml.

Why a config file: the list of models (which engine, which file, which API) changes often during experiments.
Keeping it in one YAML file means we can add or switch a model without touching any Python code, and every
script (service, command line, benchmark) reads the same list.
"""
from __future__ import annotations

from pathlib import Path

import yaml  # YAML is a simple, human-readable text format for settings

# ROOT = the project folder (two levels up from this file: slm_analyzer/config.py -> project folder).
ROOT = Path(__file__).resolve().parent.parent


def load_models(path: str | Path = ROOT / "configs" / "models.yaml") -> dict:
    """Read models.yaml and return it as a dict, with every model_path turned into a full path.

    Why the path fix: the YAML file writes paths like "models/Qwen3-4B....gguf" relative to the project folder.
    If a script is started from another folder, a relative path would point to the wrong place. Making it
    absolute here means the model file is found wherever the program is started from.
    """
    data = yaml.safe_load(Path(path).read_text(encoding="utf-8"))  # safe_load: never runs code from the file
    models = data["models"]
    for cfg in models.values():
        mp = cfg.get("model_path")
        if mp and not Path(mp).is_absolute():
            cfg["model_path"] = str(ROOT / mp)
    return data
