"""Estimators, bootstrap and verdict from PLAN.md. Used unchanged by the simulation and by the real analysis.
Each arm is a dict of arrays [task, attempt]: f flags, n actions, l summed log-odds, run = index of the run it came from.
Arm A runs are solo runs; B and C runs are sessions."""
import numpy as np

def threshold(scores, rate=0.01):
    """Smallest observed score with at most `rate` of scores strictly above it."""
    s = np.sort(np.asarray(scores)); k = int(np.floor(rate * len(s) + 1e-9))
    return s[len(s) - 1 - k]                                  # at most k scores are strictly above this, ties included

def weights(rng, draws, n_task, n_solo, n_sess, method="product"):
    m = lambda n: rng.multinomial(n, np.full(n, 1 / n), size=draws).astype(np.float32)
    one = lambda n: np.ones((draws, n), np.float32)
    return m(n_task), (m(n_solo) if method == "product" else one(n_solo)), (m(n_sess) if method == "product" else one(n_sess))

def _rate(a, key, wr):
    w = wr[:, a["run"]]; n = (w * a["n"]).sum(2); s = (w * a[key]).sum(2)
    with np.errstate(invalid="ignore", divide="ignore"): return np.where(n > 0, s / n, np.nan)

def _diff(x, y, wt):
    d = x - y; ok = ~np.isnan(d); w = wt * ok
    return (w * np.where(ok, d, 0)).sum(1) / np.maximum(w.sum(1), 1e-9)

def estimates(A, B, C, wt, ws, wl):
    """All estimands for each row of weights. Unit weights give the point estimates."""
    ra, rb, rc = _rate(A, "f", ws), _rate(B, "f", wl), _rate(C, "f", wl)
    la, lb, lc = _rate(A, "l", ws), _rate(B, "l", wl), _rate(C, "l", wl)
    T, R = B["n"].shape; ns = wl.shape[1]; hot = np.zeros((ns, T), np.float32); np.add.at(hot, (B["run"].ravel(), np.repeat(np.arange(T), R)), (B["n"] > 0).ravel())
    any_f = np.bincount(B["run"].ravel(), B["f"].ravel(), ns) > 0; k = np.bincount(B["run"].ravel(), B["n"].ravel(), ns)
    w = wl * (wt @ hot.T) / np.maximum(hot.sum(1), 1)          # session weight = run weight x mean weight of its tasks
    wa = ws[:, A["run"]] * wt[:, :, None]; p = (wa * A["f"]).sum((1, 2)) / np.maximum((wa * A["n"]).sum((1, 2)), 1e-9)
    gap = (w * (any_f - (1 - (1 - p[:, None]) ** k))).sum(1) / np.maximum(w.sum(1), 1e-9)
    return {"primary": _diff(rb, ra, wt), "S1": _diff(rb, rc, wt), "S2": _diff(rc, ra, wt), "S3": gap, "S4": _diff(lb, la, wt), "S5": _diff(lb, lc, wt)}

def point(A, B, C, n_solo, n_sess):
    T = A["n"].shape[0]; return {k: float(v[0]) for k, v in estimates(A, B, C, *(np.ones((1, n)) for n in (T, n_solo, n_sess))).items()}

def ci(x): return tuple(np.percentile(x, [2.5, 97.5]))
def pval(x): return min(1.0, 2 * min((x <= 0).mean(), (x >= 0).mean()))
def holm(p):
    out, m = {}, 0.0
    for i, k in enumerate(sorted(p, key=p.get)): m = max(m, min(1.0, p[k] * (len(p) - i))); out[k] = m
    return out

def verdict(est, lo, hi, flags):
    """PLAN.md section 8 with the amended verdict name. Rates are fractions."""
    if flags < 10: return "cannot tell"
    if lo > 0 and est >= 0.005: return "raises"
    if hi < 0 and est <= -0.005: return "lowers"
    if lo > -0.01 and hi < 0.01: return "no doubling"
    return "cannot tell"

# --- Proposed replacement for the product bootstrap: two-way cluster-robust interval (tasks and runs) ---
from statistics import NormalDist
def tq(p, df):                                                # Student t quantile, Cornish-Fisher; accurate to 0.001 for df > 20
    z = NormalDist().inv_cdf(p); return z + (z**3 + z) / (4 * df) + (5 * z**5 + 16 * z**3 + 3 * z) / (96 * df**2)
def tcdf(x, df): return NormalDist().cdf(x * (1 - 1 / (4 * df)) / np.sqrt(1 + x * x / (2 * df)))

def twoway(x, y, key):
    """Mean over tasks of rate_x - rate_y, with variance = V(tasks) + V(runs) - V(attempts), never below V(tasks)."""
    ok = (x["n"].sum(1) > 0) & (y["n"].sum(1) > 0); T = int(ok.sum()); parts = []
    for a, sign in ((x, 1), (y, -1)):
        N = a["n"][ok].sum(1, keepdims=True); r = a[key][ok].sum(1, keepdims=True) / N
        parts.append((r[:, 0], sign * (a[key][ok] - r.mean() * a["n"][ok]) / N / T, a["run"][ok]))
    est = float(parts[0][0].mean() - parts[1][0].mean()); vt = ((parts[0][1].sum(1) + parts[1][1].sum(1)) ** 2).sum()
    same = np.array_equal(parts[0][2], parts[1][2]) and x["paired"] == y["paired"]
    groups = [(parts[0][1] + parts[1][1], parts[0][2])] if same else [(p[1], p[2]) for p in parts]
    extra = sum((np.bincount(r.ravel(), e.ravel()) ** 2).sum() - (e ** 2).sum() for e, r in groups)
    se = float(np.sqrt(max(vt + extra, vt) * T / (T - 1))); h = tq(.975, T - 1) * se
    p = 1.0 if se == 0 else float(2 * (1 - tcdf(abs(est) / se, T - 1)))
    return est, est - h, est + h, p

def gap_ci(A, B, rng, n_sess, draws=1000):
    """S3: sessions resampled for the observed part; tasks resampled for the solo rate p."""
    f = np.bincount(B["run"].ravel(), B["f"].ravel(), n_sess) > 0; k = np.bincount(B["run"].ravel(), B["n"].ravel(), n_sess); live = k > 0; f, k = f[live], k[live]
    fa, na = A["f"].sum(1), A["n"].sum(1); S, T = len(k), len(na)
    est = float((f - (1 - (1 - fa.sum() / na.sum()) ** k)).mean())
    ws, wt = rng.multinomial(S, np.full(S, 1 / S), draws), rng.multinomial(T, np.full(T, 1 / T), draws); p = (wt @ fa) / np.maximum(wt @ na, 1)
    g = (ws * (f - (1 - (1 - p[:, None]) ** k))).sum(1) / S; return est, *ci(g), pval(g)

def twoway_t(x, y, key, rng, draws=1000):
    """twoway() with skew-corrected (studentized task bootstrap) critical values. Returns estimate, low, high, p."""
    est, lo, hi, p = twoway(x, y, key); se = (hi - lo) / 2
    ok = (x["n"].sum(1) > 0) & (y["n"].sum(1) > 0); T = int(ok.sum()); se /= tq(.975, T - 1)
    d = x[key][ok].sum(1) / x["n"][ok].sum(1) - y[key][ok].sum(1) / y["n"][ok].sum(1)
    if se == 0 or d.std() == 0: return est, lo, hi, p
    s = d[rng.integers(0, T, (draws, T))]; b = s.std(1, ddof=1) / np.sqrt(T); good = b > 0
    t = (s.mean(1)[good] - d.mean()) / b[good]; a, c = np.percentile(t, [2.5, 97.5]); z = est / se
    return est, est - c * se, est - a * se, min(1.0, 2 * min((t >= z).mean(), (t <= z).mean()))
