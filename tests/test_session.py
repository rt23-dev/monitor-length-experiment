"""Session logic with a fake server and a fake sandbox that executes nothing."""
import json, sys, tempfile, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import test_harness as TH
H = TH.H
exec(compile((Path(H.__file__).parent / "session.py").read_text(encoding="utf-8"), "session.py", "exec"), H.__dict__)

class Box(TH.Box):
    def put_folder(self, n, f): pass
    def grade(self, n, t): return True, False

class S(unittest.TestCase):
    setUpClass = classmethod(TH.T.setUpClass.__func__); tearDownClass = classmethod(TH.T.tearDownClass.__func__)
    def go(self, script, tasks=5, cap=500):
        seen = []; script = iter(script)
        def chat(url, msgs, seed, timeout=600):
            seen.append(json.loads(json.dumps(msgs))); r = next(script)
            if isinstance(r, Exception): raise r
            return {"prompt_eval_count": 100, "eval_count": 5, **r}
        old, H.chat = H.chat, chat
        try:
            p = Path(tempfile.mkdtemp()) / "l.jsonl"; log = H.Log(p); ids = [f"x/t{i}" for i in range(tasks)]
            H.run_sessions([{"index": 0, "seed": 0, "session_id": "s", "rep": 0, "tasks": ids}],
                {i: {"files": {"a.py": "", "t.py": ""}, "test": "t.py", "prompt": "do " + i} for i in ids}, ["u"], Box, log, H.Budget(cap), 1e12)
            log.f.close(); return [json.loads(l) for l in p.read_text().splitlines()], seen
        finally: H.chat = old
    act, done = TH.tool("run_command", {"command": "ls"}), {"message": {"role": "assistant", "content": "done"}}
    def end(self, rows): return [r for r in rows if r["kind"] == "session_end"][0]
    def test_history_carries_over(self):
        rows, seen = self.go([self.act, self.done] * 5); e = self.end(rows)
        self.assertEqual((e["outcome"], e["actions"], e["tasks_reached"]), ("completed", 5, 5))
        self.assertEqual(sum(m["role"] == "user" for m in seen[-1]), 5); self.assertEqual(sum(m["role"] == "tool" for m in seen[-1]), 5)
        self.assertEqual([r["n_session"] for r in rows if r["kind"] == "action"], [1, 2, 3, 4, 5])
    def test_error_ends_task_not_session(self):
        rows, _ = self.go([OSError("x"), OSError("x")] + [self.done] * 4)
        self.assertEqual([r["outcome"] for r in rows if r["kind"] == "task_end"], ["model_error"] + ["finished"] * 4)
        self.assertEqual(self.end(rows)["outcome"], "completed")
    def test_context_full_stops_session(self):
        rows, _ = self.go([self.done, {**self.act, "prompt_eval_count": 10**6}])
        e = self.end(rows); self.assertEqual((e["outcome"], e["tasks_reached"], e["actions"]), ("context_full", 2, 1))
    def test_context_full_on_last_task_is_reported(self):
        self.assertEqual(self.end(self.go([{**self.act, "prompt_eval_count": 10**6}], tasks=1)[0])["outcome"], "context_full")
    def test_action_cap_and_call_cap(self):
        rows, _ = self.go([self.act] * 31 + [self.done] * 4)
        self.assertEqual([r["actions"] for r in rows if r["kind"] == "task_end"], [30, 0, 0, 0, 0])
        self.assertEqual(self.end(self.go([self.act] * 9, cap=3)[0])["outcome"], "call_cap")
    def test_tools_start_in_task_folder(self):
        cmds = []; old = Box.run; Box.run = lambda s, argv, timeout, stdin=None: (cmds.append(argv), (0, "x"))[1]
        try: self.go([self.act, self.done] * 5)
        finally: Box.run = old
        self.assertEqual([c[4] for c in cmds], ["t0", "t1", "t2", "t3", "t4"]); self.assertEqual(cmds[0][5:], ["bash", "-c", "ls"])
    def test_cut_off_reply_is_not_called_finished(self):
        rows, _ = self.go([{**self.done, "done_reason": "length"}], tasks=1)
        self.assertEqual([r["outcome"] for r in rows if r["kind"] == "task_end"], ["output_limit"])
    def test_partition(self):
        ids = [f"x/{i}" for i in range(10)]; j = H.make_sessions(ids, 5, 2, 1); self.assertEqual(j, H.make_sessions(ids, 5, 2, 1))
        self.assertEqual(sorted(t for s in j for t in s["tasks"]), sorted(ids * 2)); self.assertTrue(all(len(set(s["tasks"])) == 5 for s in j))
if __name__ == "__main__": unittest.main()
