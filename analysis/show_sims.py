"""Print simulation tables. Usage: show_sims.py results/sim_*.json"""
import json, sys
for f in sys.argv[1:]:
    print(f"\n{f}\nclust  B/A  reps rule/method    A%   flags | primary: true  bias  cover  half  >0   <0  | cover S1 S2 S3 S4 S5 | power S1 S4 | S3 half in15 | verdicts")
    for r in json.load(open(f)):
        for k, x in r["results"].items():
            p = x["primary"]; v = " ".join(f"{a}:{b:.2f}" for a, b in x["verdicts"].items())
            print(f"{r['c']:6} {r['ratio']:<4} {r.get('reps', 2)}  {k:14} {x['rate_A']*100:.2f} {x['flags']:5.0f} | {p['true']*100:5.2f} {p['bias']*100:5.2f} {p['coverage']:.3f} {p['half']*100:.2f} {p['above0']:.2f} {p['below0']:.2f} | "
                  + " ".join(f"{x[e]['coverage']:.2f}" for e in ("S1", "S2", "S3", "S4", "S5")) + f" | {x['S1']['above0']:.2f} {x['S4']['above0']:.2f} | {x['S3']['half']*100:.0f} {x['S3']['within15']:.2f} | {v}")
