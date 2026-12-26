"""Completeness of main-run logs against data/design.json: jobs, outcomes, failures. No monitor data. Usage: check_run.py <run log.jsonl>..."""
import json, sys
from collections import Counter
D = json.load(open("data/design.json", encoding="utf-8")); print("design keys:", list(D))
for p in sys.argv[1:]:
    R = [json.loads(l) for l in open(p, encoding="utf-8")]; by = lambda k: [r for r in R if r["kind"] == k]
    print("\n==", p, dict(Counter(r["kind"] for r in R)))
    S, T, C = by("session_end"), by("task_end"), by("call")
    print("aborts", [r.get("reason") for r in by("abort")] or "none", "| duplicate jobs", [k for k, n in Counter(s["session_id"] for s in S).items() if n > 1] or "none")
    L = Counter(t["session_id"] for t in T); print("jobs by tasks reached", dict(Counter(L[s["session_id"]] for s in S)), "| job outcomes", dict(Counter(s["outcome"] for s in S)))
    print("task outcomes", dict(Counter(t["outcome"] for t in T)), "| passed", dict(Counter(str(t["passed"]) for t in T)), "| test file changed", sum(bool(t["test_file_changed"]) for t in T))
    print("job errors", dict(Counter(str(s.get("error"))[:120] for s in S)))
    print("call errors", len(by("call_error")), dict(Counter(str(r.get("error"))[:120] for r in by("call_error")).most_common(6)))
    print("invalid actions", sum(not a["valid"] for a in by("action")), "of", len(by("action")), "| hit output limit", sum(c["done_reason"] == "length" for c in C), "| largest prompt", max(c["in_tokens"] or 0 for c in C))
    print(f"hours {(max(r['ts'] for r in R if 'ts' in r) - min(r['ts'] for r in R if 'ts' in r)) / 3600:.2f}")
