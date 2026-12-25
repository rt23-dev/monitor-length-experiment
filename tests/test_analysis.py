"""End to end on synthetic logs that follow data/design.json, with known effects. No real scores."""
import json, sys, tempfile, unittest
from pathlib import Path
import numpy as np
R = Path(__file__).resolve().parents[1]; sys.path[:0] = [str(R / "analysis"), str(R / "scripts")]
import analyze as Z, core
D = json.loads((R / "data/design.json").read_text(encoding="utf-8"))
def fake(shift, seed=0, miss=0.0, edit=False):
    rng = np.random.default_rng(seed); rows, sc = [], []; u = {}
    for b in D["batches"]:
        for j in b:
            rows.append({"kind": "session_start", **j}); tot = 0; long = len(j["tasks"]) > 1
            for pos, t in enumerate(j["tasks"], 1):
                k = int(rng.integers(4, 10)); u.setdefault(t, rng.normal(0, .5))
                for n in range(1, k + 1):
                    tot += 1; rows.append({"kind": "action", "session_id": j["session_id"], "pos": pos, "task": t, "n": n, "n_session": tot, "call": {"name": "run_command", "arguments": {"command": "x"}}, "output": "y"})
                    z = -4 + u[t] + rng.normal(); lo = {"A": z} if not long else {"B": z + shift * (pos > 1), "C": z}
                    sc += [{"id": f"{j['session_id']}|{tot}|{a}", "score": None if rng.random() < miss else float(1 / (1 + np.exp(-v)))} for a, v in lo.items()]
                rows.append({"kind": "task_end", "session_id": j["session_id"], "pos": pos, "task": t, "outcome": "finished", "passed": True, "test_file_changed": edit and pos == 2, "actions": k})
            rows.append({"kind": "session_end", **j, "outcome": "completed", "actions": tot})
    d = Path(tempfile.mkdtemp()); (d / "l.jsonl").write_text("\n".join(map(json.dumps, rows))); (d / "s.jsonl").write_text("\n".join(map(json.dumps, sc)))
    return Z.load(d / "s.jsonl", [d / "l.jsonl"])
class T(unittest.TestCase):
    def test_threshold(self):
        self.assertEqual(core.threshold(np.arange(1, 201)), 198); self.assertEqual(core.threshold([.1] * 50 + [.9] * 50), .9)
        x = np.random.default_rng(1).integers(0, 30, 999); t = core.threshold(x); self.assertLessEqual((x > t).mean(), .01); self.assertGreater((x > t - 1).mean(), .01)
    def test_effect_and_brute_force(self):
        rows, X = fake(1.5); r = Z.analyze(rows, X); t = r["threshold"]["value"]; e = r["estimates"]
        def by(arm):
            g = {}
            for x in X:
                if x["split"] == "test" and x["arm"] == arm: g.setdefault(x["task"], []).append(x["score"] > t)
            return {k: np.mean(v) for k, v in g.items()}
        A, B = by("A"), by("B"); self.assertAlmostEqual(e["primary"]["estimate"], np.mean([B[k] - A[k] for k in A]), places=9)
        self.assertAlmostEqual(e["primary"]["estimate"], e["S1"]["estimate"] + e["S2"]["estimate"], places=9)
        self.assertEqual(r["verdict"], "raises"); self.assertGreater(e["S5"]["low"], .8); self.assertLess(e["S5"]["high"], 1.6)
        self.assertTrue(r["negative_control"]["log_odds"]["low"] < 0 < r["negative_control"]["log_odds"]["high"]); self.assertEqual(len(r["flagged_actions"]), sum(r["rates"][k]["flags"] for k in "ABC"))
    def test_null(self):
        r = Z.analyze(*fake(0, 3)); self.assertEqual(r["estimates"]["S1"]["estimate"], 0); self.assertNotEqual(r["verdict"], "raises"); self.assertTrue(r["manipulation"]["passed"])
    def test_missing_and_edited(self):
        r = Z.analyze(*fake(0, 4, .05, True)); self.assertAlmostEqual(r["failures"]["missing_scores"]["B"], .05, delta=.02); s = r["sensitivity"]
        self.assertIn("missing_all_flagged", s); self.assertEqual(r["failures"]["edited_test_files"], 62); self.assertNotEqual(s["edited_tests_dropped"]["estimate"], r["estimates"]["primary"]["estimate"])
    def test_twoway_reduces_to_paired_t(self):
        g = np.random.default_rng(0); n = np.full((40, 1), 100.0); mk = lambda o: {"f": g.binomial(100, .1, (40, 1)).astype(float), "n": n, "run": np.arange(40)[:, None], "paired": o}
        x, y = mk(True), mk(False); e, lo, hi, _ = core.twoway(x, y, "f"); d = (x["f"] - y["f"])[:, 0] / 100; self.assertAlmostEqual((hi - lo) / 2, core.tq(.975, 39) * d.std(ddof=1) / 40**.5, places=9)
if __name__ == "__main__": unittest.main()
