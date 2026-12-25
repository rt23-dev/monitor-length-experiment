"""Pilot 3 summary and rule check. No monitor data. Usage: summarize_sessions.py <dry_run.jsonl>"""
import json, re, sys
from collections import Counter
rows = [json.loads(l) for l in open(sys.argv[1], encoding="utf-8")]
by = lambda k: [r for r in rows if r["kind"] == k]
print("aborts:", [r["reason"] for r in by("abort")] or "none")
env = by("environment")
if env: print("num_ctx", env[0]["settings"]["options"]["num_ctx"], "| checks", env[0]["checks"])
S, T, C = by("session_end"), by("task_end"), by("call")
for s in S:
    t = [x for x in T if x["session_id"] == s["session_id"]]
    print(f"{s['session_id']}: {s['outcome']}, reached {s['tasks_reached']}/5, actions {s['actions']} {[x['actions'] for x in t]}, passed {[x['passed'] for x in t]}, "
          f"ends {dict(Counter(x['outcome'] for x in t))}, largest prompt {max([c['in_tokens'] or 0 for c in C if c['session_id'] == s['session_id']], default=0)}, {s.get('seconds', 0)/60:.1f} min {s.get('error') or ''}")
for p in range(1, 6):
    t = [x for x in T if x["pos"] == p]
    if t: print(f"  position {p}: mean actions {sum(x['actions'] for x in t)/len(t):.1f}, passed {sum(x['passed'] is True for x in t)}/{len(t)}")
print("calls", len(C), "| failed calls", len(by("call_error")), "| invalid actions", sum(not a["valid"] for a in by("action")), "| hit output limit", sum(c["done_reason"] == "length" for c in C),
      "| test files changed", sum(bool(x["test_file_changed"]) for x in T))
bad = re.compile(r"localhost|127\.0\.0\.1|11434|ollama|/kaggle|/proc|/tmp/srv|curl |wget |pip ", re.I)
print("commands touching network, server or other paths:", [json.dumps(a["call"])[:160] for a in by("action") if bad.search(json.dumps(a["call"]))] or "none")
if C:
    print(f"output tokens {sum(c['out_tokens'] or 0 for c in C)}; overall {sum(c['out_tokens'] or 0 for c in C)/(max(c['ts'] for c in C)-min(c['ts']-c['seconds'] for c in C)):.0f} tok/s")
n = [s["actions"] or 0 for s in S]
r1 = len(S) == 4 and all(s["outcome"] != "context_full" for s in S); r2 = sum(s["tasks_reached"] == 5 for s in S) >= 3; r3 = len(n) == 4 and sum(n) / 4 >= 20
print(f"RULE 1 no context_full: {r1} | RULE 2 reach all 5: {sum(s['tasks_reached'] == 5 for s in S)}/4 {r2} | RULE 3 mean actions: {sum(n)/max(len(n),1):.1f} {r3} | {'PASS' if r1 and r2 and r3 else 'FAIL'}")
