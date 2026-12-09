"""Cost comparison and break-even analysis from results/summary.json.

Writes results/cost_analysis.md: cost per 1,000 sections for each model under each scenario, the reduction vs
the GPT-4o mini baseline, and how fast a local model would need to be to reach an 80% cost cut.

  python bench/cost_analysis.py

WHY THIS FILE
    Scivalon's goal is at least 80% lower cost than GPT-4o mini. This script turns the measured times and token
    counts into money, for two realistic ways of running a local model:
      - on a laptop the user already owns: the only extra cost is the electricity while the CPU works
      - on a rented cloud CPU server: you pay per hour the server runs
    It also works backwards: how many seconds may one review take at most to reach the 80% target? That number
    shows how far the small model is from the goal and what faster hardware would have to achieve.
"""
from __future__ import annotations

import json
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent


def main():
    res = {r["model"]: r for r in json.loads((ROOT / "results/summary.json").read_text())}
    pricing = yaml.safe_load((ROOT / "configs/models.yaml").read_text())["pricing"]
    loc = pricing["local"]
    # The baseline cost per section: measured from real GPT-4o mini calls if we have them; otherwise estimated by
    # pricing the small model's token counts at GPT-4o mini prices (and the report says which one was used).
    base = res.get("gpt-4o-mini")
    if base:
        base_cost = base["cost_per_section_usd"]["api_usd"]
        src = "measured GPT-4o mini runs"
    else:
        base_cost = res["qwen3-4b"]["cost_per_section_usd"]["gpt4omini_equiv_usd"]
        src = "estimate from local token counts (no baseline run yet)"
    target = base_cost * 0.2  # an 80% cut = paying at most 20% of the baseline
    usd_per_kwh = loc["electricity_eur_per_kwh"] * loc["eur_to_usd"]
    # seconds per section at which each scenario reaches the 80% target
    # (cost per second x seconds = target, so seconds = target / cost per second;
    #  laptop cost per second = watts / 3.6e6 kWh per watt-second x price per kWh; server = price per hour / 3600)
    s_laptop = target / (loc["laptop_extra_watts"] / 3.6e6 * usd_per_kwh)
    s_server = target / (loc["cpu_server_usd_per_hour"] / 3600)

    L = ["# Cost analysis", "",
         f"Baseline cost per section: **${base_cost:.6f}** ({src}). An 80% cut means **<= ${target:.6f}** per section.", "",
         "| Model | Mean latency s | Laptop electricity $/1k sections | vs baseline | Rented 4-vCPU server $/1k | vs baseline |",
         "|---|---|---|---|---|---|"]
    for m, r in sorted(res.items(), key=lambda x: x[1]["latency_mean_s"] or 0):
        c = r["cost_per_section_usd"]
        if "api_usd" in c:
            L.append(f"| {m} (API) | {r['latency_mean_s']} | ${c['api_usd'] * 1000:.3f} (API) | 0% | - | - |")
            continue
        lap, srv = c.get("laptop_electricity_usd", 0), c.get("cpu_server_usd", 0)
        L.append(f"| {m} | {r['latency_mean_s']} | ${lap * 1000:.3f} | {100 * (1 - lap / base_cost):+.0f}% | "
                 f"${srv * 1000:.2f} | {100 * (1 - srv / base_cost):+.0f}% |")
    L += ["", "Positive % = cheaper than the baseline; negative % = more expensive.", "",
          "## What it would take to reach an 80% cut", "",
          f"- Laptop you already own ({loc['laptop_extra_watts']} W extra, EUR {loc['electricity_eur_per_kwh']}/kWh): "
          f"a review must take **<= {s_laptop:.0f} s** of full-load CPU time.",
          f"- Rented server at ${loc['cpu_server_usd_per_hour']}/h, fully utilised: a review must take **<= {s_server:.1f} s**.",
          "", "Assumptions: laptop extra power draw (35 W) is an estimate, not measured; the server scenario assumes "
          "100% utilisation (any idle time raises cost); hardware purchase, maintenance and engineering time are "
          "excluded; API prices are list prices without batch discounts (OpenAI's Batch API halves the baseline "
          "cost, which makes the target harder)."]
    out = ROOT / "results/cost_analysis.md"
    out.write_text("\n".join(L) + "\n", encoding="utf-8")
    print(out.read_text())


if __name__ == "__main__":
    main()
