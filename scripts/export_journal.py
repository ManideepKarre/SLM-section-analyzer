"""Turn a markdown export of the project journal into EXPERIMENT_LOG.md (keeps sections 1, 3 and 4).
  python scripts/export_journal.py <export.json or export.md>"""
import base64
import json
import re
import sys
from pathlib import Path

raw = Path(sys.argv[1]).read_text(encoding="utf-8")
try:
    t = base64.b64decode(json.loads(raw)["data"]["bytes_b64"]).decode()
except (ValueError, KeyError):
    t = raw
parts = re.split(r"(?m)^(?=## \d\. )", t)
keep = [p for p in parts if p.startswith(("## 1.", "## 3.", "## 4."))]
head = """# Experiment log

This is the full step-by-step journal of the project: every decision, command, failure and change, in the
order it happened, with the reason, the alternatives considered and the lesson. It is exported from the living
project journal (a shared document kept during the work) with `scripts/export_journal.py`.

What is left out of this export: the personal timeline/contact list and interview preparation notes. The
early "risks" and "results" placeholders are replaced by the real documents:
[docs/FAILURE_CASES.md](docs/FAILURE_CASES.md) (every failure type with examples) and [REPORT.md](REPORT.md)
(all results). Entries are numbered in the order they were written; two entries share the number 19.

"""
out = head + "\n".join(keep).replace("\\~", "~")
assert "sk-" not in out, "possible API key in the journal export"
Path(__file__).resolve().parent.parent.joinpath("EXPERIMENT_LOG.md").write_text(out, encoding="utf-8")
print(len(out), "chars")
