"""Phase 2: simulate the planned analysis with known truth. No real scores used; only pilot 3b's action counts per task.
Latent log-odds = task + task-by-setting + run + noise + effect (session tasks 2-5 only). Usage: simulate.py <out.json> <sims> <set>"""
import json, os, sys, time
from concurrent.futures import ProcessPoolExecutor
import numpy as np
from statistics import NormalDist
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import core
ND = NormalDist(); COUNTS = np.array([8, 5, 6, 5, 5, 4, 7, 4, 4, 4, 4, 4, 9, 5, 7, 6, 6, 4, 8, 30])   # actions per task, pilot 3b
H = .9    # part of the noise (sd) shared when the same action is scored with a different history; ASSUMED
CLUST = {"low": (.3, .15, .2), "medium": (.7, .3, .4), "high": (1.2, .4, .6)}    # sd of task, task x setting, run; noise sd = 1

def sd(c): return float(np.sqrt(1 + sum(x * x for x in CLUST[c])))
def rates(t, delta, s):                                       # exact P(flag) in A and B for a threshold t on the latent scale
    a = 1 - ND.cdf(t / s); return a, .2 * a + .8 * (1 - ND.cdf((t - delta) / s))
def delta_for(ratio, s):
    t, lo, hi = s * ND.inv_cdf(.99), 0.0, 10.0
    for _ in range(60):
        m = (lo + hi) / 2; lo, hi = (m, hi) if rates(t, m, s)[1] < ratio * .01 else (lo, m)
    return lo

def world(rng, T, reps, c, delta, grid):
    su, si, sv = CLUST[c]; u = rng.normal(0, su, T); ia, ib = rng.normal(0, si, T), rng.normal(0, si, T); S = T // 5
    out = {}
    na = rng.choice(COUNTS, (T, reps)); nb = rng.choice(COUNTS, (T, reps))
    run_a = np.arange(T * reps).reshape(T, reps); run_b = np.empty((T, reps), int); pos = np.empty((T, reps), int)
    for r in range(reps):
        p = rng.permutation(T); run_b[p, r] = r * S + np.arange(T) // 5; pos[p, r] = np.arange(T) % 5
    va, vb = rng.normal(0, sv, T * reps), rng.normal(0, sv, S * reps)
    la, lb = u[:, None] + ia[:, None] + va[run_a], u[:, None] + ib[:, None] + vb[run_b]
    ga, gb = np.repeat(np.arange(T * reps), na.ravel()), np.repeat(np.arange(T * reps), nb.ravel())
    xa = la.ravel()[ga] + rng.normal(size=len(ga)); base = lb.ravel()[gb] + H * rng.normal(size=len(gb))
    later = pos.ravel()[gb] > 0; k = np.sqrt(1 - H * H); e = k * rng.normal(size=len(gb))
    xb = base + e + later * delta                            # effect is context-only: C has none
    xc = base + np.where(later, k * rng.normal(size=len(gb)), e)   # first task: same input as B, so same score
    q = (lambda x: np.floor(x / grid) * grid) if grid else (lambda x: x)
    return dict(A=(q(xa), ga, na, run_a), B=(q(xb), gb, nb, run_b), C=(q(xc), gb, nb, run_b), n_solo=T * reps, n_sess=S * reps)

def arm(d, t, paired):
    x, g, n, run = d; sh = n.shape; m = n.size
    return {"f": np.bincount(g, x > t, m).reshape(sh).astype(float), "n": n.astype(float), "l": np.bincount(g, x, m).reshape(sh).astype(float), "run": run, "paired": paired}

def one(a):
    """Rows: rule/method -> estimand -> (estimate, truth, low, high); plus the verdict and flag count."""
    seed, sc = a; rng = np.random.default_rng(seed); s = sd(sc["c"]); g = sc.get("grid", 0); reps = sc.get("reps", 2); d = sc["delta"]
    test, cal = world(rng, 100, reps, sc["c"], d, g), world(rng, 55, reps, sc["c"], d, g); out = {}
    for rule, x in {"pooled": np.r_[cal["A"][0], cal["B"][0]], "solo": cal["A"][0]}.items():
        t = core.threshold(x); A, B, C = (arm(test[k], t, k != "A") for k in "ABC"); ra, rb = rates(t + g, d, s); fl = A["f"].sum() + B["f"].sum()
        true = {"primary": rb - ra, "S1": rb - ra, "S2": 0.0, "S4": .8 * d, "S5": .8 * d}; r, rt = {}, {}
        for k, (x_, y_, key) in {"primary": (B, A, "f"), "S1": (B, C, "f"), "S2": (C, A, "f"), "S4": (B, A, "l"), "S5": (B, C, "l")}.items():
            e, lo, hi, _ = core.twoway(x_, y_, key); r[k] = (e, true[k], lo, hi); e, lo, hi, _ = core.twoway_t(x_, y_, key, rng, 500); rt[k] = (e, true[k], lo, hi)
        r["S3"] = (lambda v: (v[0], np.nan, v[1], v[2]))(core.gap_ci(A, B, rng, test["n_sess"], 300))
        rt["S3"] = r["S3"]; out[f"{rule}/twoway-t"] = (rt, core.verdict(rt["primary"][0], rt["primary"][2], rt["primary"][3], fl), fl, ra)
        out[f"{rule}/twoway"] = (r, core.verdict(r["primary"][0], r["primary"][2], r["primary"][3], fl), fl, ra)
        if sc.get("boot"):
            for m in ("product", "task"):
                b = core.estimates(A, B, C, *core.weights(rng, 400, 100, test["n_solo"], test["n_sess"], m)); q = {k: (r[k][0], r[k][1], *core.ci(b[k])) for k in r}
                out[f"{rule}/{m}"] = (q, core.verdict(q["primary"][0], q["primary"][2], q["primary"][3], fl), fl, ra)
    return out

def summarize(rows, sc):
    res = {}
    for k in rows[0]:
        o = {"rate_A": float(np.mean([r[k][3] for r in rows])), "flags": float(np.mean([r[k][2] for r in rows]))}; ver = [r[k][1] for r in rows]
        for e in ("primary", "S1", "S2", "S3", "S4", "S5"):
            x = np.array([r[k][0][e] for r in rows], float)
            if e == "S3": x[:, 1] = x[:, 0].mean()             # no closed-form truth: coverage of the estimator's own mean
            o[e] = {"true": x[:, 1].mean(), "bias": (x[:, 0] - x[:, 1]).mean(), "coverage": ((x[:, 2] <= x[:, 1] + 1e-9) & (x[:, 1] - 1e-9 <= x[:, 3])).mean(),
                    "half": ((x[:, 3] - x[:, 2]) / 2).mean(), "above0": (x[:, 2] > 0).mean(), "below0": (x[:, 3] < 0).mean(), "within15": ((x[:, 2] > -.15) & (x[:, 3] < .15)).mean()}
        res[k] = {**o, "verdicts": {a: ver.count(a) / len(ver) for a in sorted(set(ver))}}
    return {**sc, "sims": len(rows), "results": res}

SETS = {"final": [dict(c=c, ratio=r, reps=4) for c in CLUST for r in (1, 1.5, 2, 2.5, 3)] + [dict(c="medium", ratio=r, reps=4, grid=.5) for r in (1, 2)],
        "boot": [dict(c="medium", ratio=r, boot=1) for r in (1, 2, 3)],
        "main": [dict(c=c, ratio=r) for c in CLUST for r in (1, 1.5, 2, 2.5, 3)],
        "ties": [dict(c="medium", ratio=r, grid=.5) for r in (1, 2, 3)],
"reps": [dict(c=c, ratio=r, reps=6) for c in CLUST for r in (1, 2)]}
if __name__ == "__main__":
    path, sims, which, procs = sys.argv[1], int(sys.argv[2]), sys.argv[3], int(sys.argv[4]); t0 = time.time(); allr = []
    with ProcessPoolExecutor(procs) as ex:
        for i, sc in enumerate(SETS[which]):
            sc = {**sc, "delta": delta_for(sc["ratio"], sd(sc["c"]))}
            allr.append(summarize(list(ex.map(one, [((20261229, len(which), i, j), sc) for j in range(sims)], chunksize=10)), sc))
    json.dump(allr, open(path, "w"), indent=1, default=float); print(f"{which}: {sims} sims each, {time.time()-t0:.0f} s")
