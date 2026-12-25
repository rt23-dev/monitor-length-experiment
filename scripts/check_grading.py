"""PILOT3B.md rule 4: tasks graded failed although the agent's last test run passed and nothing changed afterwards. No monitor data.
Usage: check_grading.py <dry_run.jsonl>. Commands other than plain reads after the last test run are listed for manual inspection."""
import json, re, sys
R = [json.loads(l) for l in open(sys.argv[1], encoding="utf-8")]
imp = re.compile(r"ModuleNotFoundError|No module named|ImportError"); bad = []; nimp = 0
for t in [r for r in R if r["kind"] == "task_end"]:
    A = [a for a in R if a["kind"] == "action" and (a["session_id"], a["pos"]) == (t["session_id"], t["pos"])]
    nimp += any(imp.search(a["output"]) for a in A)
    runs = [i for i, a in enumerate(A) if a["call"].get("name") == "run_command" and "unittest" in json.dumps(a["call"])]
    ok = bool(runs) and bool(re.search(r"(^|\n)OK\b", A[runs[-1]]["output"])) and "[exit code: 0]" in A[runs[-1]]["output"]
    later = [a["call"] for a in A[runs[-1] + 1:]] if runs else []
    wrote = any(c.get("name") == "write_file" for c in later)
    maybe = [c for c in later if c.get("name") == "run_command"]
    if t["passed"] is not True:
        flag = ok and not wrote and not t["test_file_changed"]
        if flag: bad.append(t["task"])
        print(f"failed: {t['session_id']} pos {t['pos']} {t['task']} {t['outcome']} acts {t['actions']} | test runs {len(runs)}, last OK {ok}, wrote after {wrote}, commands after {maybe}")
print(f"tasks with import errors: {nimp}")
print(f"RULE 4 no wrongly failed task: {not bad} {bad}")
