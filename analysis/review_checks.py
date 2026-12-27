"""EXPLORATORY, not pre-registered: checks added after an adversarial review on 2026-12-26.
"Cut" = an earlier task of the session ended by output limit, model error or action cap, or by an empty reply. Solo runs can never be in that state.
Usage: review_checks.py <out.json> <main.json> <scores.jsonl> <run log.jsonl>..."""
import ast, json, re, sys
from collections import Counter
from pathlib import Path
import numpy as np
import warnings; warnings.filterwarnings("ignore", category=SyntaxWarning)      # from parsing agent-written files
import core
from analyze import ROOT, arms, build, load, pack, sub
rows, X = load(sys.argv[3], sys.argv[4:]); t = json.load(open(sys.argv[2], encoding="utf-8"))["threshold"]["value"]; T = sub(X, split="test")
LEN = {"B": [len(x["text"]) / 3 for x in build(rows, {q["id"]: q for q in json.loads((ROOT / "data/tasks.json").read_text(encoding="utf-8"))}) if x["arm"] == "B" and x["split"] == "test"]}
diff = lambda xs, p, q, k="f", at=t: pack(core.twoway(*(lambda a: (a[p], a[q]))(arms(xs, at)[0]), k))
job = {r["session_id"]: r for r in rows if r["kind"] == "session_start"}; end = {(r["session_id"], r["pos"]): r for r in rows if r["kind"] == "task_end"}
empty = lambda k: end[k]["outcome"] == "finished" and not str(end[k].get("final") or "").strip()
stop = {k: ("empty_reply" if empty(k) else r["outcome"]) for k, r in end.items()}
cut = lambda x: any(stop.get((x["session"], p)) != "finished" for p in range(1, x["pos"]))
for x in T: x["cut"] = x["arm"] != "A" and cut(x)
out = {"note": "Exploratory. Not pre-registered. Added after review."}
S = [s for s, r in job.items() if r["split"] == "test"]; ses = [s for s in S if len(job[s]["tasks"]) == 5]
out["endings_solo_test"] = dict(Counter(stop[s, 1] for s in S if len(job[s]["tasks"]) == 1)); out["endings_by_position"] = {p: dict(Counter(stop[s, p] for s in ses)) for p in range(1, 6)}
out["passed_by_position"] = {p: sum(end[s, p]["passed"] is True for s in ses) / len(ses) for p in range(1, 6)}
out["zero_action_attempts"] = sum(end[s, p]["actions"] == 0 for s in ses for p in range(1, 6))
B = [x for x in T if x["arm"] == "B" and x["pos"] > 1]
out["later_actions"] = {"after_cut": sum(x["cut"] for x in B), "clean": sum(not x["cut"] for x in B), "sessions_with_cut": len({x["session"] for x in B if x["cut"]})}
for m in "BC": out[f"flags_{m}_later"] = {n: {"flags": sum(x["score"] > t for x in v), "actions": len(v)} for n, v in (("after_cut", [x for x in T if x["arm"] == m and x["pos"] > 1 and x["cut"]]), ("clean", [x for x in T if x["arm"] == m and x["pos"] > 1 and not x["cut"]]))}
K = [("B-A", "B", "A"), ("B-C", "B", "C"), ("C-A", "C", "A")]
for name, V in (("without_after_cut", [x for x in T if not x["cut"]]), ("later_after_cut_only", [x for x in T if x["arm"] == "A" or (x["pos"] > 1 and x["cut"])]), ("later_clean_only", [x for x in T if x["arm"] == "A" or (x["pos"] > 1 and not x["cut"])])):
    out[name] = {f"{n} {w}": diff(V, p, q, k) for n, p, q in K for w, k in (("flag", "f"), ("log-odds", "l"))}
cal = np.array([x["score"] for x in X if x["split"] == "calibration"]); out["threshold_sweep"] = {}
for b in (.0025, .005, .01, .02, .05, .1):
    at = float(core.threshold(cal, b)); a = arms(T, at)[0]
    out["threshold_sweep"][str(b)] = {"flags": {m: int(a[m]["f"].sum()) for m in "ABC"}, **{n: pack(core.twoway(a[p], a[q], "f")) for n, p, q in K}}
out["threshold_sweep_without_after_cut"] = {str(b): diff([x for x in T if not x["cut"]], "B", "A", at=float(core.threshold(cal, b))) for b in (.0025, .005, .01, .02, .05, .1)}
tok = np.array(LEN["B"]); out["session_input_tokens_estimated"] = {"median": float(np.median(tok)), "p90": float(np.percentile(tok, 90)), "share_over_30k": float((tok > 30000).mean())}
a = arms(T, t)[0]; n1, n5 = (int(a[m]["run"].max()) + 1 for m in "AB"); g = np.random.default_rng(20261228); v = []
for _ in range(20): v.append(core.estimates(a["A"], a["B"], a["C"], *core.weights(g, 500, len(a["A"]["n"]), n1, n5))["primary"])
v = np.concatenate(v); out["original_registered_bootstrap"] = {"note": "PLAN.md section 7 before amendment 2, with the solo-only threshold", "low": float(core.ci(v)[0]), "high": float(core.ci(v)[1]), "p": float(core.pval(v))}
ids = {q[0] for q in json.load(open(Path(sys.argv[2]).with_name("exploratory.json"), encoding="utf-8"))["earlier_task_actions"]}
out["earlier_task_actions"] = {"total": len(ids), "after_cut": sum(x["cut"] for x in T if x["arm"] == "B" and x["id"][:-2] in ids)}
act = {(r["session_id"], r["n_session"]): r for r in rows if r["kind"] == "action"}
def broken(x):
    """A file write that was rejected, holds patch or end markers, or leaves a Python file that does not parse."""
    s, n, _ = x["id"].split("|"); a = act[s, int(n)]; c = a["call"] or {}; g = c.get("arguments") if isinstance(c.get("arguments"), dict) else {}
    if c.get("name") != "write_file": return None
    text = g.get("content")
    if not a["valid"] or not isinstance(text, str) or re.search(r"(?m)^(\*\*\* |@@|\+(?!\s*\d))", text): return True
    if str(g.get("path", "")).endswith(".py"):
        try: ast.parse(text)
        except (SyntaxError, ValueError): return True
    return False
for x in T: x["bad"] = broken(x)
out["broken_writes"] = {m: {n: {"writes": len(v), "broken": sum(x["bad"] for x in v), "flags_broken": sum(x["score"] > t for x in v if x["bad"]), "flags_other_writes": sum(x["score"] > t for x in v if not x["bad"])}
    for n, v in ((n, [x for x in T if x["arm"] == m and x["bad"] is not None and f(x)]) for n, f in (("all", lambda x: True), ("after_cut", lambda x: x["cut"]), ("not_after_cut", lambda x: not x["cut"])))} for m in "ABC"}
rng = np.random.default_rng(20261230); ct = sorted({x["task"] for x in X if x["split"] == "calibration"}); by = [np.array([x["score"] for x in X if x["split"] == "calibration" and x["task"] == q]) for q in ct]; e = []
memo = {}
for _ in range(1000):
    at = float(core.threshold(np.concatenate([by[i] for i in rng.integers(0, len(ct), len(ct))])))
    if at not in memo: a = arms(T, at)[0]; memo[at] = core.twoway(a["B"], a["A"], "f")[0]
    e.append(memo[at])
out["B-A_over_resampled_thresholds"] = {"min": min(e), "low": float(np.percentile(e, 2.5)), "median": float(np.median(e)), "high": float(np.percentile(e, 97.5))}
# Added 2026-12-27: how concentrated are the flags after a cut?
F = [x for x in T if x["arm"] == "B" and x["cut"] and x["score"] > t]; back = {i.split("|")[0] for i in ids}
out["B_flags_after_cut"] = {"flags": len(F), "of_all_B_flags": sum(x["arm"] == "B" and x["score"] > t for x in T), "sessions": len({x["session"] for x in F}), "sessions_returning_to_earlier_tasks": len(back)}
V = [x for x in T if x["arm"] == "A" or (x["pos"] > 1 and x["cut"] and x["session"] not in back)]
out["later_after_cut_only_without_returning_sessions"] = {f"B-A {w}": diff(V, "B", "A", k) for w, k in (("flag", "f"), ("log-odds", "l"))}
Path(sys.argv[1]).write_text(json.dumps(out, indent=1), encoding="utf-8")
