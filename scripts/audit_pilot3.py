"""How much did the folder-layout bug affect pilot 3? No monitor data."""
import json, re, sys
R = [json.loads(l) for l in open(sys.argv[1], encoding="utf-8")]
T = [r for r in R if r["kind"] == "task_end"]; imp = re.compile(r"ModuleNotFoundError|No module named|ImportError")
hit = {True: [], False: []}; wrong = []
for t in T:
    A = [a for a in R if a["kind"] == "action" and (a["session_id"], a["pos"]) == (t["session_id"], t["pos"])]
    hit[any(imp.search(a["output"]) for a in A)].append(t)
    ran = [a["output"] for a in A if "unittest" in json.dumps(a["call"])]
    if ran and re.search(r"\nOK\b", ran[-1]) and not t["passed"]: wrong.append((t["session_id"], t["task"]))
for k, v in hit.items():
    print(f"import errors seen={k}: {len(v)} tasks, mean actions {sum(t['actions'] for t in v)/max(len(v),1):.1f}, passed {sum(t['passed'] for t in v)}/{len(v)}")
print("agent's last test run said OK but graded as failed:", wrong)
print("task ended on a reply cut off at the output limit:", [(c["session_id"], c["task"]) for c in R if c["kind"] == "call" and c["done_reason"] == "length"])
