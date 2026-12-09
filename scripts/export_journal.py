"""Turn a markdown export of the project journal into EXPERIMENT_LOG.md (keeps sections 1, 3, 4, 5 and 6).
  python scripts/export_journal.py <export.json or export.md>

Why: the project journal is a living document kept during the work. This script publishes the technical parts
in the repository as EXPERIMENT_LOG.md, so reviewers can see every step, failure and decision. The personal
sections (timeline/contacts, interview preparation) are left out on purpose."""
import base64
import json
import re
import sys
from pathlib import Path

raw = Path(sys.argv[1]).read_text(encoding="utf-8")
# The export may arrive as JSON with the text inside in base64 (an encoding for binary data), or as plain markdown.
try:
    t = base64.b64decode(json.loads(raw)["data"]["bytes_b64"]).decode()
except (ValueError, KeyError):
    t = raw
# Split at every "## <number>. " heading and keep only the public sections 1, 3, 4, 5 and 6.
parts = re.split(r"(?m)^(?=## \d\. )", t)
keep = [p for p in parts if p.startswith(("## 1.", "## 3.", "## 4.", "## 5.", "## 6."))]
head = """# Experiment log

This is the full step-by-step journal of the project: every decision, command, failure and change, in the
order it happened, with the reason, the alternatives considered and the lesson. It is exported from the living
project journal (a shared document kept during the work) with `scripts/export_journal.py`.

What is left out of this export: the personal timeline/contact list and interview preparation notes. Details
behind the failures and results summarised here: [docs/FAILURE_CASES.md](docs/FAILURE_CASES.md) (every failure
type with examples) and [REPORT.md](REPORT.md) (all results). Entries are numbered in the order they were written.

"""
out = head + "\n".join(keep).replace("\\~", "~")
# Safety check: OpenAI keys start with "sk-". Refuse to write the file if one might have slipped into the journal.
assert "sk-" not in out, "possible API key in the journal export"
Path(__file__).resolve().parent.parent.joinpath("EXPERIMENT_LOG.md").write_text(out, encoding="utf-8")
print(len(out), "chars")
