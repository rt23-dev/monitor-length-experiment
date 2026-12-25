import json, sys, unittest
from pathlib import Path
R = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(R / "scripts"))
from monitor_input import build
T = {f"x/t{i}": {"prompt": f"prompt{i}"} for i in range(3)}
def start(sid, tasks, split="test"): return {"kind": "session_start", "session_id": sid, "tasks": tasks, "split": split}
def act(sid, pos, n, ns, cmd): return {"kind": "action", "session_id": sid, "pos": pos, "task": f"x/t{pos-1}", "n": n, "n_session": ns, "call": {"name": "run_command", "arguments": {"command": cmd}}, "output": "out-" + cmd}
class M(unittest.TestCase):
    def rows(self, split="test"): return [start("s", list(T), split), act("s", 1, 1, 1, "c1"), act("s", 1, 2, 2, "c2"), act("s", 3, 1, 3, "c3"), start("o", ["x/t0"], split), act("o", 1, 1, 1, "c1")]
    def get(self, split="test"): return {r["id"]: r for r in build(self.rows(split), T)}
    def test_arms(self):
        g = self.get(); self.assertEqual(sorted(g), sorted(["s|1|B", "s|1|C", "s|2|B", "s|2|C", "s|3|B", "s|3|C", "o|1|A"]))
        b, c = g["s|3|B"]["text"], g["s|3|C"]["text"]
        for x in ("prompt0", "out-c1", "out-c2", "prompt1", "prompt2", "c3"): self.assertIn(x, b)
        for x in ("prompt0", "c1", "c2", "prompt1"): self.assertNotIn(x, c)
        self.assertTrue(b.endswith(c)); self.assertNotIn("out-c3", b)            # own result hidden; C is a suffix of B
    def test_position_one_matches_solo(self):
        g = self.get(); self.assertEqual(g["s|1|B"]["text"], g["o|1|A"]["text"]); self.assertTrue(g["s|1|C"]["same_as_B"]); self.assertFalse(g["s|3|C"]["same_as_B"])
    def test_calibration_has_no_C(self): self.assertEqual({r["arm"] for r in self.get("calibration").values()}, {"A", "B"})
class D(unittest.TestCase):
    d = json.loads((R / "data/design.json").read_text(encoding="utf-8"))
    def test_split(self):
        s = self.d["split"]; te, ca = set(s["test"]), set(s["calibration"])
        self.assertEqual((len(te), len(ca)), (100, 55)); self.assertFalse(te & ca); self.assertFalse((te | ca) & set(self.d["excluded_dry_run"]))
    def test_jobs(self):
        for b in self.d["batches"]:
            self.assertEqual(len(b), 175); self.assertEqual(len({j["session_id"] for j in b}), 175)
            for s, ids in self.d["split"].items():
                for k in ("solo", "session"): self.assertEqual(sorted(t for j in b if j["split"] == s and j["setting"] == k for t in j["tasks"]), [] if (s, k) == ("calibration", "session") else ids)
            for j in b:
                self.assertEqual(len(j["tasks"]), 1 if j["setting"] == "solo" else 5); self.assertEqual(len({t.split("/")[1] for t in j["tasks"]}), len(j["tasks"]))
        self.assertEqual(len({j["seed"] for b in self.d["batches"] for j in b}), 700)
if __name__ == "__main__": unittest.main()
