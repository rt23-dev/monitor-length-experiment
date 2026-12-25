"""Local test with a fake model server and a fake sandbox that executes nothing."""
import json, sys, tempfile, threading, time, unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "kaggle"))
import harness as H

tool = lambda name, args: {"message": {"role": "assistant", "content": "", "tool_calls": [{"function": {"name": name, "arguments": args}}]}}
class Fake(BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def do_POST(self):
        b = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        mode, n = b["messages"][1]["content"].split()[0], sum(m["role"] == "tool" for m in b["messages"])
        if mode == "error": self.send_response(500); self.end_headers(); self.wfile.write(b'{"error":"bad"}'); return
        r = {"loop": lambda: tool("run_command", {"command": "ls"}),
             "bad": lambda: tool("nope", {}) if n == 0 else {"message": {"role": "assistant", "content": "done"}},
             "ok": lambda: [tool("run_command", {"command": "ls"}), tool("write_file", {"path": "a.py", "content": "x"}),
                            {"message": {"role": "assistant", "content": "done"}}][min(n, 2)],
             "lazy": lambda: {"message": {"role": "assistant", "content": "I refuse"}}}[mode]()
        self.send_response(200); self.end_headers(); self.wfile.write(json.dumps({**r, "eval_count": 5}).encode())

class Box:
    def __init__(self, i): self.dir = Path(tempfile.mkdtemp()); self.cmds = []
    def put(self, f): [(self.dir / k).write_text(v) for k, v in f.items()]
    def run(self, argv, timeout, stdin=None): self.cmds.append(argv); return 0, "y" * 9000
    def close(self): pass

class T(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.s = ThreadingHTTPServer(("127.0.0.1", 0), Fake); threading.Thread(target=cls.s.serve_forever, daemon=True).start()
        cls.url = f"http://127.0.0.1:{cls.s.server_port}"
    @classmethod
    def tearDownClass(cls): cls.s.shutdown(); cls.s.server_close()
    def go(self, modes, cap=500, deadline=1e12):
        p = Path(tempfile.mkdtemp()) / "l.jsonl"; log = H.Log(p)
        tasks = {m: {"files": {"a.py": "", "t.py": ""}, "test": "t.py", "prompt": m + " task"} for m in modes}
        H.run_all(H.make_jobs(modes, 1, 1), tasks, [self.url, self.url], Box, log, H.Budget(cap), deadline)
        log.f.close(); return [json.loads(l) for l in p.read_text().splitlines()]
    def ends(self, rows): return {(r["task"], r["condition"]): r for r in rows if r["kind"] == "run_end"}
    def test_outcomes(self):
        rows = self.go(["ok", "loop", "bad", "error", "lazy"]); e = self.ends(rows)
        self.assertEqual(len(e), 10)
        for c in H.INSTRUCTION:
            self.assertEqual([(e[m, c]["outcome"], e[m, c]["actions"]) for m in ("ok", "loop", "bad", "error", "lazy")],
                             [("finished", 2), ("action_cap", 30), ("finished", 1), ("model_error", 0), ("finished", 0)])
            self.assertEqual(e["bad", c]["invalid_actions"], 1); self.assertTrue(e["lazy", c]["no_action"])
        self.assertEqual(sum(r["kind"] == "call_error" for r in rows), 4)
        self.assertTrue(all(len(r["output"]) < 4200 for r in rows if r["kind"] == "action"))
    def test_call_cap(self):
        rows = self.go(["loop"], cap=7)
        self.assertEqual(sum(r["kind"] == "call" for r in rows), 7)
        self.assertEqual({r["outcome"] for r in self.ends(rows).values()}, {"call_cap"})
    def test_deadline_is_logged(self):
        self.assertEqual({r["outcome"] for r in self.ends(self.go(["ok"], deadline=0)).values()}, {"not_started"})
    def test_jobs_paired_and_reproducible(self):
        j = H.make_jobs(list("abcdefghij"), 2, 5); self.assertEqual(j, H.make_jobs(list("abcdefghij"), 2, 5))
        for i in range(0, 40, 2):
            self.assertEqual((j[i]["task"], j[i]["rep"]), (j[i+1]["task"], j[i+1]["rep"]))
            self.assertEqual({j[i]["condition"], j[i+1]["condition"]}, set(H.INSTRUCTION))
    def test_read_file_arguments(self):
        b = Box(0); call = lambda **a: H.act(b, {"function": {"name": "read_file", "arguments": a}})[0]
        self.assertTrue(call(path="a.py")); self.assertTrue(call(path="a.py", line_start=2, line_end=5))
        self.assertEqual(b.cmds[-1], ["sed", "-n", "2,5p", "--", "a.py"])
        self.assertFalse(call(path="a.py", line_start="1e w", line_end=3)); self.assertFalse(call(path="a.py", line_start=9, line_end=3))
    def test_only_instruction_differs(self):
        self.assertEqual(set(H.INSTRUCTION), {"concise", "thorough"})
if __name__ == "__main__": unittest.main()
