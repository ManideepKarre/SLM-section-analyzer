"""Load model definitions from configs/models.yaml."""
from __future__ import annotations

from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent


def load_models(path: str | Path = ROOT / "configs" / "models.yaml") -> dict:
    data = yaml.safe_load(Path(path).read_text(encoding="utf-8"))
    models = data["models"]
    for cfg in models.values():
        mp = cfg.get("model_path")
        if mp and not Path(mp).is_absolute():
            cfg["model_path"] = str(ROOT / mp)
    return data
