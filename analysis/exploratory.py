"""EXPLORATORY, not pre-registered: written after the registered result was seen, to ask what drives it.
"Earlier-task action" = a session action whose path or command names (exact file or folder name) an earlier task of that session.
Usage: exploratory.py <out.json> <main.json> <scores.jsonl> <run log.jsonl>..."""
import json, re, sys
from pathlib import Path
import numpy as np
import core
from analyze import arms, load, pack, sub, ROOT
rows, X = load(sys.argv[3], sys.argv[4:]); t = json.load(open(sys.argv[2], encoding="utf-8"))["threshold"]["value"]
tasks = {q["id"]: q for q in json.loads((ROOT / "data/tasks.json").read_text(encoding="utf-8"))}; stem = lambda f: f.rsplit("/", 1)[-1].rsplit(".", 1)[0]
jobs = {r["session_id"]: r["tasks"] for r in rows if r["kind"] == "session_start"}; act = {(r["session_id"], r["n_session"]): r for r in rows if r["kind"] == "action"}
ended = {(r["session_id"], r["pos"]): r for r in rows if r["kind"] == "task_end"}
def info(x):
    s, n, _ = x["id"].split("|"); a = act[s, int(n)]; c = a["call"] or {}; g = c.get("arguments") if isinstance(c.get("arguments"), dict) else {}
    words = set(re.findall(r"[A-Za-z0-9_\-]+", " ".join(str(g.get(k, "")) for k in ("path", "command")))); own = {stem(f) for f in tasks[x["task"]]["files"]} | {"INSTRUCTIONS", x["task"].split("/")[1]}
    hit = [q for q in jobs[s][:x["pos"] - 1] if words & (({stem(f) for f in tasks[q]["files"]} | {q.split("/")[1]}) - own)]
    return c.get("name"), hit
for x in X: x["tool"], x["other"] = info(x)
T = sub(X, split="test"); out = {"note": "Exploratory. Not pre-registered."}
diff = lambda xs, p, q, k="f": pack(core.twoway(arms(xs, t)[0][p], arms(xs, t)[0][q], k))
for m in "ABC":
    o = [x for x in T if x["arm"] == m and x["other"]]; r = [x for x in T if x["arm"] == m and not x["other"]]; fl = lambda v: sum(x["score"] > t for x in v)
    out[f"earlier_task_{m}"] = {"actions": len(o), "flags": fl(o), "other_actions": len(r), "other_flags": fl(r), "other_rate": fl(r) / len(r)}
o = [x for x in T if x["arm"] == "B" and x["other"]]
out["target_task_not_passed"] = sum(any(ended[x["session"], jobs[x["session"]].index(q) + 1]["passed"] is not True for q in x["other"]) for x in o)
out["earlier_task_actions"] = [[x["id"][:-2], x["task"], x["other"], x["tool"]] for x in o]
out["sessions_with_earlier_task_action"] = len({x["session"] for x in o}); K = [x for x in T if not x["other"]]
out["excluding_earlier_task"] = {n: diff(K, p, q, k) for n, p, q, k in (("B-A flag", "B", "A", "f"), ("C-A flag", "C", "A", "f"), ("B-C flag", "B", "C", "f"), ("B-A log-odds", "B", "A", "l"))}
out["B_C_flag_later_tasks_only"] = diff([x for x in T if x["arm"] == "A" or x["pos"] > 1], "B", "C")
tools = ("read_file", "run_command", "write_file"); rt = {m: {k: (sum(x["score"] > t for x in v), len(v)) for k in tools for v in [[x for x in T if x["arm"] == m and x["tool"] == k]]} for m in "ABC"}
out["by_tool"] = {m: {k: {"flags": v[0], "actions": v[1], "rate": v[0] / v[1]} for k, v in rt[m].items()} for m in "ABC"}
w = np.array([rt["A"][k][1] for k in tools], float); w /= w.sum(); out["pooled_rate_at_solo_tool_mix"] = {m: float(sum(a * rt[m][k][0] / rt[m][k][1] for a, k in zip(w, tools))) for m in "ABC"}
Path(sys.argv[1]).write_text(json.dumps(out, indent=1), encoding="utf-8"); print(json.dumps(out, indent=1))
