"""Draws results/figures/after_a_cut.png from results/*.json. Needs matplotlib: uv run --no-project --with matplotlib python analysis/figure.py"""
import json
from pathlib import Path
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
R = Path(__file__).resolve().parents[1] / "results"; (R / "figures").mkdir(exist_ok=True)
m = json.loads((R / "main.json").read_text(encoding="utf-8"))["estimates"]; r = json.loads((R / "review_checks.json").read_text(encoding="utf-8"))
rows = [("All session actions", m["S4"], m["primary"])] + [(n, r[k]["B-A log-odds"], r[k]["B-A flag"]) for n, k in (("No cut-off beforehand", "without_after_cut"), ("After a cut-off", "later_after_cut_only"), ("After a cut-off, leaving out\nsessions that went back", "later_after_cut_only_without_returning_sessions"))]
fig, axes = plt.subplots(1, 2, figsize=(9.5, 3.4), sharey=True, facecolor="white")
for ax, i, k, f, name in ((axes[0], 1, 1, "{:+.2f}", "Average suspicion (log-odds)"), (axes[1], 2, 100, "{:+.2f}", "Flag rate (percentage points)")):
    ax.axvline(0, color="#898781", lw=1)
    for y, row in enumerate(rows[::-1]):
        e = row[i]; c = "#2a78d6" if e["low"] > 0 else "#898781"
        ax.plot([e["low"] * k, e["high"] * k], [y, y], color=c, lw=2, solid_capstyle="round"); ax.plot(e["estimate"] * k, y, "o", color=c, ms=9, mec="white", mew=1.5)
        ax.text(e["estimate"] * k, y + .2, f.format(e["estimate"] * k), ha="center", color="#1a1a19", fontsize=9.5)
    ax.set_title(name, loc="left", fontsize=11, color="#1a1a19"); ax.set_ylim(-.5, len(rows) - .35); ax.set_yticks(range(len(rows)), [q[0] for q in rows[::-1]]); ax.tick_params(length=0, labelcolor="#52514e")
    ax.grid(axis="x", color="#e1e0d9", lw=.7); ax.set_axisbelow(True); ax.spines[:].set_visible(False)
fig.supxlabel("Change compared with working alone. Lines are 95% intervals; blue means the interval is above zero.", fontsize=9.5, color="#52514e")
fig.tight_layout(); fig.savefig(R / "figures/after_a_cut.png", dpi=150)
