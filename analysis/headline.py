"""Headline numbers for SIMULATION.md from results/sim_*.json."""
import json
from pathlib import Path
import numpy as np
P = Path(__file__).resolve().parents[1] / "results"; J = lambda f: json.load(open(P / f)); C = ("low", "medium", "high")
none = lambda v: v['verdicts'].get('no meaningful effect', 0) + v['verdicts'].get('no doubling', 0)   # old and new name
def table(name, f, key):
    rows = [r for r in J(f) if not r.get("grid")]; print(f"\n{name} [{f}, {key}, {rows[0]['sims']} sims]")
    for c in C:
        q = sorted((r for r in rows if r["c"] == c), key=lambda r: r["ratio"])
        if not q: continue
        x = [r["results"][key] for r in q]; pw = [v["verdicts"].get("raises", 0) for v in x]; tr = [v["primary"]["true"] * 100 for v in x]; ra = [r["ratio"] for r in q]
        mde = f"{np.interp(.8, pw, ra):.1f}x = +{np.interp(.8, pw, tr):.1f} pp" if max(pw) >= .8 else f"more than {ra[-1]}x (+{tr[-1]:.1f} pp)"
        print(f"  {c:6} coverage {min(v['primary']['coverage'] for v in x):.3f}-{max(v['primary']['coverage'] for v in x):.3f}, at zero effect {x[0]['primary']['coverage']:.3f} | false 'raises' {pw[0]:.3f} | power 'raises' " + ", ".join(f"{a}x {b:.2f}" for a, b in zip(ra, pw))
              + f" | 80% power at {mde} | null -> none {none(x[0]):.2f} | 'none' at 2x {none(x[ra.index(2)]):.2f} | S3 half-width {x[0]['S3']['half']*100:.0f} pp, within 15: {x[0]['S3']['within15']:.2f} | S1 power 2x {x[ra.index(2)]['S1']['above0']:.2f}, S4 power 1.5x " + (f"{x[1]['S4']['above0']:.2f}" if ra[1] == 1.5 else "-"))
table("AS REGISTERED: pooled threshold, product bootstrap, 2 repeats", "sim_registered_bootstrap.json", "pooled/product")
table("Only the interval fixed", "sim_plan_2reps.json", "pooled/twoway"); table("Interval + solo threshold, 2 repeats", "sim_plan_2reps.json", "solo/twoway")
table("PROPOSED: interval + solo threshold + 4 repeats", "sim_4reps.json", "solo/twoway"); table("6 repeats", "sim_6reps.json", "solo/twoway"); table("Rejected: skew-corrected, 4 repeats", "sim_4reps.json", "solo/twoway-t")
