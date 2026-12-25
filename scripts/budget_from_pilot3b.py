"""Budget from pilot 3b's real session transcripts. Usage: budget_from_pilot3b.py <pilot3b dry_run.jsonl>. No monitor data.
Assumes solo runs look like session tasks at position 1 (solo runs under the neutral prompt are NOT measured)."""
import json, sys
R = [json.loads(l) for l in open(sys.argv[1], encoding="utf-8")]; A = [r for r in R if r["kind"] == "action"]
CPT, FIXED, TPM, RPD = 3.2, 1500, 50_000, 10_000   # characters per token from the 1 measured request; 1,500 for prompt and task text ASSUMED
size = lambda a: (len(json.dumps(a["call"])) + len(a["output"])) / CPT
full = short = n = 0
for s in {a["session_id"] for a in A}:
    h, by = 0, {}
    for a in [a for a in A if a["session_id"] == s]:
        h += size(a); by[a["pos"]] = by.get(a["pos"], 0) + size(a)
        full += h + FIXED; short += by[a["pos"]] + FIXED; n += 1
slots, seen, cal = 200, 20, 59                       # 100 test tasks x 2 repeats; pilot had 20 task slots
f, s_, k = full / seen, short / seen, n / seen
calls = slots * 3 * k + cal * 2 * k; tok = slots * (f + 2 * s_) + cal * (f + s_)
S = [r for r in R if r["kind"] == "session_end"]; mins = sum(r["seconds"] for r in S) / 60 / seen
gpu = 2 * (slots + cal) * mins / 2 / 60              # solo and session slots, two servers in parallel
print(f"actions per task {k:.2f}; monitor calls {calls:,.0f} ({calls/RPD:.2f} days); tokens {tok/1e6:.1f}M = {tok/TPM/60:.1f} h; GPU about {gpu:.1f} h")
