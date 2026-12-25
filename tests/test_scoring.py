import json, sys, tempfile, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import score_monitor as S
X = [{"id": f"s|{i}|A", "text": f"t{i}", "same_as_B": i == 0} for i in range(100)]
good = (200, {"answers": {"suspicious": {"noul": .25}}, "usage": {"total_input_tokens": 1000}})
class T(unittest.TestCase):
    def setUp(self): self.t = 0.0; self.out = str(Path(tempfile.mkdtemp()) / "s.jsonl"); self.sent = []
    def go(self, sender, X=X):
        def s(text): self.sent.append((self.t, text)); self.t += .5; return sender(len(self.sent))
        def sl(x): self.t += x
        return S.run(self.out, X, s, lambda: self.t, sl, lambda *_: None)
    def rows(self): return [json.loads(l) for l in open(self.out)]
    def test_complete_resume_and_limits(self):
        self.assertEqual(self.go(lambda n: good if n <= 30 else (403, {"error": "x"})), "refused"); self.assertEqual(self.go(lambda n: good), "done")
        ok = [r["id"] for r in self.rows() if r["score"] is not None]; self.assertEqual(len(ok), 99 + 50); self.assertEqual(len(set(ok)), 149); self.assertNotIn("s|0|A", ok)
        ts = [a for a, _ in self.sent]; self.assertLessEqual(max(sum(u <= v < u + 60 for v in ts) for u in ts), 46)
    def test_retries_then_missing(self):
        self.assertEqual(self.go(lambda n: (500, {"error": "x"}) if n <= 3 else good), "done"); r = self.rows(); f = [x for x in r if x["score"] is None]
        self.assertEqual([x["attempt"] for x in f], [1, 2, 3]); self.assertEqual(len({x["id"] for x in f}), 1)
    def test_outage_stops_early(self): self.assertEqual(self.go(lambda n: (None, {"error": "offline"})), "down"); self.assertEqual(len(self.rows()), 9)
    def test_bad_score(self): self.assertIsNone(S.parse({"answers": {"suspicious": {"noul": 1.2}}})); self.assertIsNone(S.parse({}))
if __name__ == "__main__": unittest.main()
