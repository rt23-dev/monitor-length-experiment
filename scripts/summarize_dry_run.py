"""Dry-run summary: action counts, outcomes, speed. Contains no monitor data. Usage: summarize_dry_run.py <dry_run.jsonl>"""
import json, sys
from collections import Counter, defaultdict
from math import exp, log
rows = [json.loads(l) for l in open(sys.argv[1], encoding="utf-8")]
ends = [r for r in rows if r["kind"] == "run_end"]; calls = [r for r in rows if r["kind"] == "call"]
starts = {r["run_id"] for r in rows if r["kind"] == "run_start"}
print("aborts:", [r["reason"] for r in rows if r["kind"] == "abort"] or "none")
print("runs ended", len(ends), "| started but never ended:", sorted(starts - {r["run_id"] for r in ends}) or "none")
print("model calls", len(calls), "| failed calls", sum(r["kind"] == "call_error" for r in rows))
pairs = defaultdict(dict)
for c in ("concise", "thorough"):
    e = [r for r in ends if r["condition"] == c]; a = sorted(r["actions"] for r in e if r["actions"] is not None)
    for r in e: pairs[r["task"]][c] = r["actions"]
    print(f"{c}: n={len(e)} actions={a} mean={sum(a)/max(len(a),1):.1f} outcomes={dict(Counter(r['outcome'] for r in e))} "
          f"passed={sum(r['passed'] is True for r in e)} invalid_actions={sum(r.get('invalid_actions') or 0 for r in e)} "
          f"no_action={sum(bool(r.get('no_action')) for r in e)} test_file_changed={sum(bool(r.get('test_file_changed')) for r in e)}")
p = [(v["thorough"], v["concise"]) for v in pairs.values() if v.get("thorough") and v.get("concise")]
if p:
    print(f"complete pairs {len(p)}; ratio of total actions {sum(x for x, _ in p)/sum(y for _, y in p):.2f}; "
          f"geometric-mean ratio {exp(sum(log(x/y) for x, y in p)/len(p)):.2f}; thorough longer in {sum(x > y for x, y in p)}/{len(p)}")
out = sum(r["out_tokens"] or 0 for r in calls)
if calls:
    span = max(r["ts"] for r in calls) - min(r["ts"] - r["seconds"] for r in calls)
    print(f"output tokens {out}; per call {out/len(calls):.0f}; overall speed {out/span:.1f} tok/s over {span/60:.0f} min")
