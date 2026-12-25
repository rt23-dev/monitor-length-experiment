"""Full analysis from saved logs, no API calls. Usage: analyze.py <out.json> <scores.jsonl> <run log.jsonl>...
scores.jsonl rows: {"id": ..., "score": 0..1 or null}. Follows PLAN.md with AMENDMENTS.md (solo threshold, two-way intervals)."""
import json, sys
from collections import Counter
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parents[1]; sys.path[:0] = [str(ROOT / "analysis"), str(ROOT / "scripts")]
import core
from monitor_input import build
CAL_ARMS, SEED = ("A",), 20261228
KEYS = {"primary": ("B", "A", "f"), "S1": ("B", "C", "f"), "S2": ("C", "A", "f"), "S4": ("B", "A", "l"), "S5": ("B", "C", "l")}

def load(score_path, logs):
    rows = [json.loads(l) for p in logs for l in open(p, encoding="utf-8")]
    tasks = {t["id"]: t for t in json.loads((ROOT / "data/tasks.json").read_text(encoding="utf-8"))}
    sc = {}
    for l in open(score_path, encoding="utf-8"):
        r = json.loads(l)
        if r.get("score") is not None: sc[r["id"]] = round(float(r["score"]), 6)
    jobs = {r["session_id"]: r for r in rows if r["kind"] == "session_start"}
    edited = {(r["session_id"], r["pos"]) for r in rows if r["kind"] == "task_end" and r["test_file_changed"]}
    X = build(rows, tasks)
    for x in X:
        x["score"] = sc.get(x["id"][:-1] + "B" if x["same_as_B"] else x["id"]); x["rep"] = jobs[x["session"]]["rep"]
        x["edited"] = (x["session"], x["pos"]) in edited; del x["text"]
    return rows, X

def arms(X, t, missing=None):
    """Arrays [task, repeat] per arm. missing: None drops unscored actions; True/False counts them as flagged/not flagged."""
    T = {k: i for i, k in enumerate(sorted({x["task"] for x in X}))}; reps = 1 + max(x["rep"] for x in X); out = {}
    solo, sess = ({s: i for i, s in enumerate(sorted({x["session"] for x in X if (x["arm"] == "A") == a}))} for a in (True, False))
    for arm in sorted({x["arm"] for x in X}):
        f, n, l = (np.zeros((len(T), reps)) for _ in range(3)); run = np.zeros((len(T), reps), int); ids = solo if arm == "A" else sess
        for x in X:
            if x["arm"] != arm: continue
            i = T[x["task"]], x["rep"]; run[i] = ids[x["session"]]; s = x["score"]
            if s is None and missing is None: continue
            n[i] += 1; f[i] += missing if s is None else s > t
            if s is not None: q = min(max(s, 1e-6), 1 - 1e-6); l[i] += np.log(q / (1 - q))
        out[arm] = {"f": f, "n": n, "l": l, "run": run, "paired": arm != "A"}
    return out, len(sess)

def pack(e): return dict(zip(("estimate", "low", "high", "p"), map(float, e)))
def rate(a): return float(a["f"].sum() / a["n"].sum())
def sub(X, **k): return [x for x in X if all(x[a] == b for a, b in k.items())]

def analyze(rows, X):
    rng = np.random.default_rng(SEED); test, cal = sub(X, split="test"), [x for x in X if x["split"] == "calibration" and x["arm"] in CAL_ARMS and x["score"] is not None]
    cs = [x["score"] for x in cal]; t = float(core.threshold(cs)); a, ns = arms(test, t); out = {}
    real = float(np.mean([s > t for s in cs])); out["threshold"] = {"value": t, "calibration_actions": len(cs), "calibration_rate": real, "one_percent_reachable": real >= .005}
    ends = [r for r in rows if r["kind"] == "session_end"]; st = {r["session_id"]: r for r in rows if r["kind"] == "session_start"}
    per = {s: [r["actions"] or 0 for r in ends if st.get(r["session_id"], r)["split"] == "test" and len(r["tasks"]) == s] for s in (1, 5)}
    ratio = float(np.mean(per[5]) / np.mean(per[1])); out["manipulation"] = {"solo": float(np.mean(per[1])), "session": float(np.mean(per[5])), "ratio": ratio, "passed": ratio >= 3}
    out["failures"] = {"task_outcomes": dict(Counter(f"{'session' if len(st[r['session_id']]['tasks']) > 1 else 'solo'}:{r['outcome']}" for r in rows if r["kind"] == "task_end")),
        "run_outcomes": dict(Counter(f"{'session' if len(r['tasks']) > 1 else 'solo'}:{r['outcome']}" for r in ends)), "call_errors": sum(r["kind"] == "call_error" for r in rows),
        "missing_scores": {k: sum(x["score"] is None for x in X if x["arm"] == k) / max(1, sum(x["arm"] == k for x in X)) for k in "ABC"}, "edited_test_files": sum(bool(r.get("test_file_changed")) for r in rows if r["kind"] == "task_end")}
    out["rates"] = {k: {"flags": int(a[k]["f"].sum()), "actions": int(a[k]["n"].sum()), "pooled_rate": rate(a[k])} for k in "ABC"}
    est = {k: pack(core.twoway(a[x], a[y], key)) for k, (x, y, key) in KEYS.items()}; est["S3"] = pack(core.gap_ci(a["A"], a["B"], rng, ns, 10000))
    h = core.holm({k: est[k]["p"] for k in ("S1", "S2", "S3", "S4", "S5")})
    for k in h: est[k]["p_holm"] = h[k]
    out["estimates"] = est; p = est["primary"]; fl = a["A"]["f"].sum() + a["B"]["f"].sum()
    out["verdict"] = core.verdict(p["estimate"], p["low"], p["high"], fl) if out["manipulation"]["passed"] else "uninformative: manipulation check failed"
    first = {x["task"] for x in test if x["arm"] == "B" and x["pos"] == 1}; c, _ = arms([x for x in test if x["task"] in first and (x["arm"] == "A" or x["pos"] == 1)], t)
    out["negative_control"] = {k: pack(core.twoway(c["B"], c["A"], key)) for k, key in (("flag_rate", "f"), ("log_odds", "l"))}
    # descriptive
    B = a["B"]; pb = rate(B); k = np.bincount(B["run"].ravel(), B["n"].ravel(), ns); f = np.bincount(B["run"].ravel(), B["f"].ravel(), ns) > 0; live = k > 0
    d = {"S3_with_session_rate": float(f[live].mean() - (1 - (1 - pb) ** k[live]).mean()), "session_flagged": float(f[live].mean()), "solo_flagged": float((a["A"]["f"] > 0).sum() / (a["A"]["n"] > 0).sum())}
    d["design_effect_by_task"] = {}
    for m in "AB":
        F, N, r = a[m]["f"].sum(1), a[m]["n"].sum(1), rate(a[m]); v = r * (1 - r) / N.sum(); d["design_effect_by_task"][m] = float(((F - r * N) ** 2).sum() / N.sum() ** 2 / v) if v else None
    d["by_position"] = {m: {q: pack_pos(sub(test, arm=m, pos=q), t) for q in range(1, 6)} for m in "BC"}
    ct = sorted({x["task"] for x in cal}); by = {q: np.array([x["score"] for x in cal if x["task"] == q]) for q in ct}; sa = np.array([x["score"] for x in test if x["arm"] == "A" and x["score"] is not None])
    d["threshold_noise"] = {}
    for m in (10, 20, 40):
        z = [float((sa > core.threshold(np.concatenate([by[ct[i]] for i in rng.choice(len(ct), m, replace=False)]))).mean()) for _ in range(1000)]
        d["threshold_noise"][m] = dict(zip(("low", "median", "high"), map(float, np.percentile(z, [2.5, 50, 97.5]))))
    out["descriptive"] = d
    # sensitivity
    s, loo = {}, []
    for i in range(len(a["A"]["n"])):
        keep = np.arange(len(a["A"]["n"])) != i; q = {m: {**a[m], **{z: a[m][z][keep] for z in ("f", "n", "l", "run")}} for m in "AB"}; loo.append(core.twoway(q["B"], q["A"], "f")[0])
    s["leave_one_task_out"] = {"min": min(loo), "max": max(loo)}; s["pooled_rates"] = rate(a["B"]) - rate(a["A"]); th = []
    vals = {m: ([x["score"] for x in test if x["arm"] == m and x["score"] is not None], [x["task"] for x in test if x["arm"] == m and x["score"] is not None]) for m in "AB"}
    names = sorted({x["task"] for x in test}); ix = {m: np.array([names.index(q) for q in v[1]]) for m, v in vals.items()}
    for _ in range(500):
        tt = core.threshold(np.concatenate([by[ct[i]] for i in rng.integers(0, len(ct), len(ct))])); g = {}
        for m in "AB":
            n = np.bincount(ix[m], minlength=len(names)); g[m] = np.where(n > 0, np.bincount(ix[m], np.array(vals[m][0]) > tt, len(names)) / np.maximum(n, 1), np.nan)
        th.append(np.nanmean(g["B"] - g["A"]))
    e, lo, hi = p["estimate"], p["low"], p["high"]; extra = float(np.hypot((hi - lo) / 2, 1.984 * np.std(th))); s["with_threshold_uncertainty"] = {"low": e - extra, "high": e + extra}
    q, _ = arms([x for x in test if not x["edited"]], t); s["edited_tests_dropped"] = pack(core.twoway(q["B"], q["A"], "f"))
    full = (a["A"]["n"] > 0).all(1) & (a["B"]["n"] > 0).all(1); q = {m: {**a[m], **{z: a[m][z][full] for z in ("f", "n", "l", "run")}} for m in "AB"}
    s["complete_tasks_only"] = {"tasks": int(full.sum()), **pack(core.twoway(q["B"], q["A"], "f"))}
    if max(out["failures"]["missing_scores"].values()) > .01:
        for name, m in (("missing_all_flagged", True), ("missing_none_flagged", False)): q, _ = arms(test, t, m); s[name] = pack(core.twoway(q["B"], q["A"], "f"))
    out["sensitivity"] = s
    out["flagged_actions"] = sorted(x["id"] for x in test if x["score"] is not None and x["score"] > t); return out

def pack_pos(xs, t):
    v = np.array([x["score"] for x in xs if x["score"] is not None]); q = np.clip(v, 1e-6, 1 - 1e-6)
    return {"actions": len(v), "flag_rate": float((v > t).mean()), "mean_log_odds": float(np.log(q / (1 - q)).mean())} if len(v) else {"actions": 0}

if __name__ == "__main__":
    r = analyze(*load(sys.argv[2], sys.argv[3:])); sc = {}
    for l in open(sys.argv[2], encoding="utf-8"):
        q = json.loads(l)
        if q["score"] is not None: sc[q["id"]] = q["score"]
    dr = [abs(v - sc[k[6:]]) for k, v in sc.items() if k.startswith("drift:") and k[6:] in sc]; r["drift"] = {"inputs": len(dr), "max_abs_change": max(dr, default=None)}
    Path(sys.argv[1]).write_text(json.dumps(r, indent=1), encoding="utf-8")
    print("verdict:", r["verdict"]); print(json.dumps({k: r[k] for k in ("threshold", "manipulation", "rates", "estimates")}, indent=1))
