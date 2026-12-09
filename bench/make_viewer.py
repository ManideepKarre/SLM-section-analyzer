"""Build results/viewer.html: side-by-side outputs of every model for every section, with quote checks
highlighted. Meant for manual review of quality and failure cases (open it in any browser, no server needed).

  python bench/make_viewer.py

Why: numbers alone can hide problems (a review can have exact quotes and still say something wrong). This page
puts every model's review of the same section side by side, with the section text and the planted flaws, so a
person can read and compare them. Quotes are coloured by the quote check (green = exact, red = made up), so
wrong quotes stand out immediately. It is a single HTML file, so it can be opened or sent without any server.
"""
from __future__ import annotations

import html
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from slm_analyzer.quotes import check_quote  # noqa: E402

# Background colour per quote class: green = exact, yellow = right words but formatting/ellipsis,
# orange = almost right, red = made up or too short.
COLORS = {"exact": "#e5f4e4", "format_only": "#f9eeda", "elided": "#f9eeda", "near_miss": "#f9ece7",
          "fabricated": "#fbebeb", "too_short": "#fbebeb"}


def esc(s):
    """Make text safe to put inside HTML (so "<" in a paper is shown as text, not read as a tag)."""
    return html.escape(str(s or ""))


def render_review(rv: dict, src: str) -> str:
    """One review as HTML. Quotes are shown as the model wrote them (before repair), coloured by their check."""
    def q(item):
        orig = item.get("quote_original", item["quote"])
        st = check_quote(orig, src)["status"]
        return (f'<div class="q" style="background:{COLORS[st]}">&ldquo;{esc(orig)}&rdquo; '
                f'<span class="tag">{st}</span></div>')
    out = [f"<p><b>Summary.</b> {esc(rv['summary'])}</p><p><b>Strengths</b></p>"]
    for s in rv["strengths"]:
        out.append(f"<div class=item>{esc(s['point'])}{q(s)}</div>")
    out.append("<p><b>Issues</b></p>")
    for i in rv["issues"]:
        out.append(f"<div class=item><span class='sev {i['severity']}'>{i['severity']}</span> {esc(i['point'])}"
                   f"<div class=fix>Fix: {esc(i['suggestion'])}</div>{q(i)}</div>")
    out.append("<p><b>Improvements</b></p><ol>" + "".join(f"<li>{esc(x)}</li>" for x in rv["suggested_improvements"])
               + "</ol>")
    return "".join(out)


def main():
    """Collect run 0 of every model for every section and write one page with a column per model."""
    items =[json.loads(l) for l in (ROOT / "data/benchmark/set_v1.jsonl").read_text(encoding="utf-8").splitlines() if l]
    runs = {}
    for f in sorted((ROOT / "results/raw").glob("*.jsonl")):
        for l in f.read_text(encoding="utf-8").splitlines():
            r = json.loads(l)
            if r.get("run", 0) == 0:
                runs.setdefault(r["item_id"], {})[f.stem] = r
    models = sorted({m for v in runs.values() for m in v})
    parts = ["""<!doctype html><html><head><meta charset=utf-8><title>Benchmark outputs</title><style>
body{font-family:system-ui,sans-serif;margin:16px;color:#222;background:#fff}h2{margin-top:40px;border-top:2px solid #ccc;padding-top:12px}
.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(330px,1fr));gap:12px}.col{border:1px solid #ddd;border-radius:6px;padding:10px;font-size:13px}
.q{margin:4px 0 8px;padding:4px 6px;border-radius:4px;font-style:italic}.tag{font-style:normal;font-size:11px;color:#555}
.sev{font-size:11px;padding:1px 5px;border-radius:3px;background:#eee}.sev.major{background:#fbebeb;color:#a00}
.fix{color:#355;margin:2px 0}.item{margin-bottom:6px}details{margin:8px 0}pre{white-space:pre-wrap;font-size:12px;background:#f7f7f7;padding:8px}
.seed{background:#fff3cd;padding:6px;border-radius:4px}.meta{color:#666;font-size:12px}</style></head><body>
<h1>Benchmark outputs (run 0 of each model)</h1><p>Quote colours: green = exact, yellow = format-only/elided, orange = near-miss,
red = fabricated or too short.</p>"""]
    for it in items:
        parts.append(f"<h2>{esc(it['id'])}</h2><p><b>{esc(it['paper_title'])}</b>, section: {esc(it['section_name'])} "
                     f"({it['n_chars']} chars)</p>")
        if it.get("seeded"):
            parts.append("<div class=seed><b>Planted flaws:</b><ul>" + "".join(
                f"<li>[{esc(s['type'])}] {esc(s['sentence'])}</li>" for s in it["seeded"]) + "</ul></div>")
        parts.append(f"<details><summary>Section text</summary><pre>{esc(it['text'])}</pre></details><div class=grid>")
        for m in models:
            r = runs.get(it["id"], {}).get(m)
            if not r:
                parts.append(f"<div class=col><h3>{esc(m)}</h3><p class=meta>not run yet</p></div>")
                continue
            meta = r.get("meta") or {}
            body = render_review(r["review"], it["text"]) if r.get("ok") else \
                f"<p style='color:#a00'>FAILED: {esc((meta.get('attempts') or [{}])[0].get('error') or r.get('error'))}</p>"
            parts.append(f"<div class=col><h3>{esc(m)}</h3><p class=meta>{meta.get('latency_s')} s, "
                         f"{meta.get('prompt_tokens')} in / {meta.get('completion_tokens')} out tokens</p>{body}</div>")
        parts.append("</div>")
    parts.append("</body></html>")
    out = ROOT / "results" / "viewer.html"
    out.write_text("".join(parts), encoding="utf-8")
    print("wrote", out)


if __name__ == "__main__":
    main()
