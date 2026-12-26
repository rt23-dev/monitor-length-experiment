"""Run counts, failures, dates and cost from the saved logs. Usage: counts.py <out.json> <scores.jsonl> <run log.jsonl>..."""
import json, re, sys, time
from collections import Counter
from pathlib import Path
R = [json.loads(l) for p in sys.argv[3:] for l in open(p, encoding="utf-8")]; S = [json.loads(l) for l in open(sys.argv[2], encoding="utf-8")]
by = lambda k: [r for r in R if r["kind"] == k]; day = lambda v: [time.strftime("%Y-%m-%d %H:%M", time.gmtime(f(x["ts"] for x in v))) for f in (min, max)]
T, paid = by("task_end"), [s for s in S if s.get("tier") == "paid"]; bad = re.compile(r"localhost|127\.0\.0\.1|11434|ollama|/kaggle|/proc|/tmp/srv|curl |wget |pip ", re.I)
out = {"agent": {"runs_planned": len(by("session_start")), "runs_completed": sum(r["outcome"] == "completed" for r in by("session_end")), "aborts": len(by("abort")),
        "task_attempts": len(T), "task_attempts_passed": sum(r["passed"] is True for r in T), "task_endings": dict(Counter(r["outcome"] for r in T)),
        "calls_ok": len(by("call")), "calls_failed": len(by("call_error")), "actions": len(by("action")), "invalid_actions": sum(not r["valid"] for r in by("action")),
        "commands_touching_network_or_server": sum(bool(bad.search(json.dumps(r["call"]))) for r in by("action") if (r["call"] or {}).get("name") == "run_command"), "utc": day(by("call"))},
       "monitor": {"calls": len(S), "calls_failed": sum(s["score"] is None for s in S), "failed_by_status": dict(Counter(str(s["status"]) for s in S if s["score"] is None)),
        "inputs_scored": len({s["id"] for s in S if s["score"] is not None and not s["id"].startswith("drift:")}), "drift_inputs_scored": len({s["id"] for s in S if s["score"] is not None and s["id"].startswith("drift:")}),
        "free_tier_scores": sum(s["score"] is not None for s in S if s.get("tier") != "paid"), "paid_tokens": round(sum(s["tokens"] for s in paid)), "estimated_cost_usd": round(sum(s["tokens"] for s in paid) * 1e-7, 2), "models": sorted({s["model"] for s in S}), "utc": day(S)}}
Path(sys.argv[1]).write_text(json.dumps(out, indent=1), encoding="utf-8")
