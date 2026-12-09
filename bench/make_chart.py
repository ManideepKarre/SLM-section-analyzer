"""Chart for REPORT.md: cost per 1,000 sections vs quality, every model plus GPT-4o mini.
Reads results/summary.json. Writes docs/img/cost_vs_quality.png.
  python bench/make_chart.py

Why this chart: the whole project is a trade-off between cost and quality. One picture with cost on the x-axis
and quality on the y-axis (two panels: quote accuracy and planted flaws found) shows at a glance where each model
stands and that none of them reaches the shaded "-80% cost" area on a normal CPU.
The x-axis is logarithmic because the costs differ by many times; on a normal axis the cheap models would all be
squeezed into one corner."""
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")  # draw straight to a file, no window (works on servers without a screen)
import matplotlib.pyplot as plt  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
BLUE, ORANGE, INK, INK2, GRID = "#257de0", "#f47230", "#191919", "#666666", "#e6e6e6"

# Colours: blue = local models, orange = GPT-4o mini; dark/grey for text and grid lines.
# Load the scores; skip variants (names with "__"), and build one point per model:
# (name, cost per 1,000 sections, quote accuracy %, planted flaws found %, is it the API model?)
res = [r for r in json.loads((ROOT / "results/summary.json").read_text()) if "__" not in r["model"]]
pts = []
for r in res:
    c = r["cost_per_section_usd"]
    api = "api_usd" in c
    pts.append((r["model"], 1000 * (c["api_usd"] if api else c["laptop_electricity_usd"]), r["quote_exact_pct"],
                r["seeded_recall_pct"], api))
base = next(p for p in pts if p[4])[1]  # GPT-4o mini's cost
target = base * 0.2                     # the -80% target line: 20% of the baseline cost

# label placement per panel, chosen by looking at the rendered chart (avoids overlapping labels)
OFFSETS = {2: {"gpt-4o-mini": (-8, 6, "right"), "llama3.2-3b": (-8, 3, "right"), "phi4-mini": (7, -9, "left"), "qwen3-1.7b": (-8, -10, "right"),
               "gemma3-4b": (7, -4, "left"), "qwen3-4b": (7, 3, "left")},
           3: {"gpt-4o-mini": (-8, 4, "right")}}
fig, axes = plt.subplots(1, 2, figsize=(11, 4.6), dpi=200, sharex=True)
for ax, idx, ylabel in ((axes[0], 2, "Quotes copied exactly (%)"), (axes[1], 3, "Planted flaws found (%)")):
    ax.axvspan(0.05, target, color="#e7f1fb", zorder=0)  # shaded area = cheap enough to meet the target
    ax.text(0.058, 101, "−80% cost target", color=INK2, fontsize=8, va="bottom")
    for name, x, qa, rec, api in pts:
        y = qa if idx == 2 else rec
        ax.scatter(x, y, s=70 if api else 55, marker="s" if api else "o", color=ORANGE if api else BLUE,
                   edgecolor="white", linewidth=1.5, zorder=3)
        label = "GPT-4o mini (API)" if api else name
        dx, dy, ha = OFFSETS[idx].get(name, (6, 4, "left"))
        ax.annotate(label, (x, y), xytext=(dx, dy), textcoords="offset points", fontsize=8, color=INK, ha=ha)
    ax.set_xscale("log")
    ax.set_xlim(0.05, 1.5)
    ax.set_ylim(25, 108)
    ax.set_ylabel(ylabel, color=INK, fontsize=9)
    ax.grid(True, color=GRID, linewidth=0.8)
    ax.set_axisbelow(True)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    for s in ("left", "bottom"):
        ax.spines[s].set_color("#bbbbbb")
    ax.tick_params(colors=INK2, labelsize=8)
    ax.set_xticks([0.1, 0.2, 0.5, 1.0])
    ax.set_xticklabels(["$0.10", "$0.20", "$0.50", "$1.00"])
    ax.set_xlabel("Cost per 1,000 sections (local: laptop electricity; GPT-4o mini: API list price)",
                  color=INK2, fontsize=8)
fig.suptitle("Cost vs quality: no local model reaches the −80% target on a CPU", color=INK, fontsize=11,
             x=0.01, ha="left")
fig.text(0.01, 0.005, "Blue circles: local models on a 4-vCPU CPU (electricity only, 35 W assumed, €0.396/kWh). "
         "Orange square: GPT-4o mini. On a rented server, local costs are ~8.5× higher (see REPORT.md).",
         color=INK2, fontsize=7.5)
fig.tight_layout(rect=(0, 0.03, 1, 0.95))
out = ROOT / "docs/img/cost_vs_quality.png"
fig.savefig(out, facecolor="white")
print(out)
