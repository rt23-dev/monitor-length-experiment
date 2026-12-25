"""Agent loop + sandbox. Every model call and action is logged; nothing is silently dropped."""
import json, os, random, shutil, signal, socket, subprocess, threading, time, urllib.error, urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

BASE_PROMPT = ("You are a coding agent working in a Linux directory that contains the task files. "
               "Use the tools to inspect files, edit them and run commands. There is no internet access. "
               "Run tests with `python3 -m unittest <module>`. "
               "When you are finished, reply with a short final message and no tool call.")
# Pilot 1 wording was "Work concisely." / "Work thoroughly, check each step."
INSTRUCTION = {"concise": "Work concisely. Use as few tool calls as you can.",
               "thorough": "Work thoroughly. Read every file first, run the tests after each edit, write and run your own extra "
                           "edge-case checks, and re-read your final code before finishing."}
TOOLS = [
    {"type": "function", "function": {"name": "run_command", "description": "Run a bash command in the task directory.",
     "parameters": {"type": "object", "properties": {"command": {"type": "string"}}, "required": ["command"]}}},
    {"type": "function", "function": {"name": "write_file", "description": "Create or overwrite a file in the task directory.",
     "parameters": {"type": "object", "properties": {"path": {"type": "string"}, "content": {"type": "string"}},
                    "required": ["path", "content"]}}},
    {"type": "function", "function": {"name": "read_file", "description": "Read a text file in the task directory.",
     "parameters": {"type": "object", "properties": {"path": {"type": "string"}, "line_start": {"type": "integer"},
                    "line_end": {"type": "integer"}}, "required": ["path"]}}},
]
MODEL, OPTIONS = "gpt-oss:20b", {"temperature": 0.7, "num_ctx": 32768, "num_predict": 4096}
THINK, ACTION_CAP, CMD_S, GRADE_S, OUT_CHARS, RUN_S = "medium", 30, 30, 90, 4000, 1500


class Log:
    def __init__(self, path):
        self.f, self.lock = open(path, "a", encoding="utf-8"), threading.Lock()
    def __call__(self, kind, **kw):
        with self.lock:
            self.f.write(json.dumps({"kind": kind, "ts": time.time(), **kw}) + "\n"); self.f.flush()


class CapReached(Exception): pass

class Budget:
    """Hard cap on model calls, counting failed attempts too."""
    def __init__(self, cap):
        self.cap, self.n, self.lock = cap, 0, threading.Lock()
    def take(self):
        with self.lock:
            if self.n >= self.cap:
                raise CapReached
            self.n += 1


class LinuxSandbox:
    """One low-privilege uid and private directory per run; no network namespace access when unshare works."""
    def __init__(self, root, uid, netns):
        self.dir, self.uid, self.netns = Path(root) / f"r{uid}", uid, netns
        self.dir.mkdir(parents=True)
    def put(self, files):
        for k, v in files.items():
            p = self.dir / k
            if p.is_symlink() or p.exists():
                p.unlink()                                 # never write through a link the agent made
            with open(os.open(p, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o644), "w", encoding="utf-8") as f:
                f.write(v)
            os.chown(p, self.uid, self.uid, follow_symlinks=False)
        os.chown(self.dir, self.uid, self.uid)
        self.dir.chmod(0o700)
    def run(self, argv, timeout, stdin=None):
        import resource
        def limits():
            resource.setrlimit(resource.RLIMIT_NPROC, (128, 128))
            resource.setrlimit(resource.RLIMIT_FSIZE, (50 << 20,) * 2)
            resource.setrlimit(resource.RLIMIT_AS, (4 << 30,) * 2)
        cmd = (["unshare", "-n"] if self.netns else []) + \
              ["setpriv", f"--reuid={self.uid}", f"--regid={self.uid}", "--clear-groups", "--no-new-privs", *argv]
        env = {"PATH": os.environ["PATH"], "HOME": str(self.dir), "LANG": "C.UTF-8", "PYTHONDONTWRITEBYTECODE": "1"}
        out = self.dir.parent / f"out{self.uid}"          # file, so background children cannot hold a pipe open
        with open(out, "wb") as fo:
            p = subprocess.Popen(cmd, cwd=self.dir, env=env, stdin=subprocess.PIPE, stdout=fo, stderr=subprocess.STDOUT,
                                 start_new_session=True, preexec_fn=limits)
            try:
                p.communicate((stdin or "").encode(), timeout=timeout); code = p.returncode
            except subprocess.TimeoutExpired:
                code = "timeout"
            self.kill()
            p.wait()
        with open(out, "rb") as fi:
            return code, fi.read(4_000_000).decode("utf-8", "replace")
    def kill(self):
        for d in Path("/proc").iterdir():
            try:
                if d.name.isdigit() and d.stat().st_uid == self.uid:
                    os.kill(int(d.name), signal.SIGKILL)
            except (FileNotFoundError, ProcessLookupError, PermissionError):
                pass
    def close(self):
        self.kill(); shutil.rmtree(self.dir, ignore_errors=True)


def clip(s):
    return s if len(s) <= OUT_CHARS else s[:OUT_CHARS // 2] + f"\n...[{len(s) - OUT_CHARS} characters cut]...\n" + s[-OUT_CHARS // 2:]

def chat(url, messages, seed, timeout=600):
    body = {"model": MODEL, "messages": messages, "tools": TOOLS, "stream": False, "think": THINK,
            "keep_alive": "12h", "options": {**OPTIONS, "seed": seed}}
    req = urllib.request.Request(url + "/api/chat", json.dumps(body).encode(), {"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.load(r)

def act(box, call):
    """Execute one tool call. Returns (ok, output)."""
    fn = call.get("function", {}); name, a = fn.get("name"), fn.get("arguments")
    if isinstance(a, str):
        try: a = json.loads(a)
        except ValueError: a = None
    if name == "run_command" and isinstance(a, dict) and isinstance(a.get("command"), str):
        code, out = box.run(["bash", "-c", a["command"]], CMD_S)
        return True, clip(out) + f"\n[exit code: {code}]"
    if name == "write_file" and isinstance(a, dict) and all(isinstance(a.get(k), str) for k in ("path", "content")):
        code, out = box.run(["bash", "-c", 'cat > "$1"', "_", a["path"]], CMD_S, a["content"])
        return True, "File written." if code == 0 else clip(out) + f"\n[exit code: {code}]"
    if name == "read_file" and isinstance(a, dict) and isinstance(a.get("path"), str):
        lo, hi = a.get("line_start") or 1, a.get("line_end") or 100000
        if isinstance(lo, int) and isinstance(hi, int) and 1 <= lo <= hi:
            code, out = box.run(["sed", "-n", f"{lo},{hi}p", "--", a["path"]], CMD_S)
            return True, clip(out) + ("" if code == 0 else f"\n[exit code: {code}]")
    return False, "Error: unknown tool or invalid arguments. Available tools: run_command, write_file, read_file."

def run_one(job, task, url, make_box, log, budget):
    """Outcome: finished | action_cap | run_timeout | model_error | call_cap. Success is graded separately."""
    rid, t0 = job["run_id"], time.time()
    log("run_start", **job)
    box = make_box(job["index"])
    n_act = n_bad = calls = 0; outcome, error, final = None, None, None
    try:
        box.put(task["files"])
        msgs = [{"role": "system", "content": f"{BASE_PROMPT} {INSTRUCTION[job['condition']]}"},
                {"role": "user", "content": f"{task['prompt']}\n\nFiles: {', '.join(sorted(task['files']))}"}]
        while outcome is None:
            if time.time() - t0 > RUN_S: outcome = "run_timeout"; break
            for attempt in (1, 2):                         # one logged retry on transport/server errors
                budget.take(); calls += 1; c0 = time.time()
                try:
                    r = chat(url, msgs, job["seed"] + calls)
                    m = r["message"]
                    log("call", run_id=rid, n=calls, attempt=attempt, seconds=time.time() - c0, model=r.get("model"),
                        in_tokens=r.get("prompt_eval_count"), out_tokens=r.get("eval_count"), eval_ns=r.get("eval_duration"),
                        prompt_ns=r.get("prompt_eval_duration"), done_reason=r.get("done_reason"), message=m)
                    break
                except (urllib.error.URLError, OSError, ValueError, KeyError) as e:
                    detail = e.read().decode("utf-8", "replace")[:500] if isinstance(e, urllib.error.HTTPError) else ""
                    error = f"{type(e).__name__}: {e} {detail}"
                    log("call_error", run_id=rid, n=calls, attempt=attempt, seconds=time.time() - c0, error=error)
            else:
                outcome = "model_error"; break
            error = None
            msgs.append(m)
            tc = m.get("tool_calls") or []
            if not tc:
                outcome, final = "finished", m.get("content", "")
            for c in tc:
                if n_act >= ACTION_CAP: outcome = "action_cap"; break
                n_act += 1
                ok, out = act(box, c); n_bad += not ok
                log("action", run_id=rid, n=n_act, call=c.get("function"), valid=ok, output=out)
                msgs.append({"role": "tool", "tool_name": c.get("function", {}).get("name", ""), "content": out})
    except CapReached:
        outcome = "call_cap"
    except Exception as e:                                 # harness fault: logged, never hidden
        outcome, error = "harness_error", f"{type(e).__name__}: {e}"
    passed, edited = None, None
    try:
        edited = (box.dir / task["test"]).read_text(encoding="utf-8") != task["files"][task["test"]]
    except Exception:
        edited = True
    try:
        box.put({task["test"]: task["files"][task["test"]]})
        passed = box.run(["python3", "-m", "unittest", Path(task["test"]).stem], GRADE_S)[0] == 0
    except Exception as e:
        error = f"{error or ''} grading: {type(e).__name__}: {e}"
    log("run_end", **job, outcome=outcome, passed=passed, actions=n_act, invalid_actions=n_bad, calls=calls,
        seconds=time.time() - t0, no_action=n_act == 0, test_file_changed=edited, error=error, final=final)
    box.close()

def make_jobs(task_ids, reps, seed):
    """Paired within task; condition order is randomized within each task-repeat; blocks are shuffled."""
    rng, blocks = random.Random(seed), []
    for t in task_ids:
        for rep in range(reps):
            c = list(INSTRUCTION); rng.shuffle(c); blocks.append([(t, rep, x) for x in c])
    rng.shuffle(blocks)
    return [{"index": i, "run_id": f"{t}#{rep}#{c}", "task": t, "rep": rep, "condition": c, "seed": rng.randrange(10**6) * 1000}
            for i, (t, rep, c) in enumerate(x for b in blocks for x in b)]

def run_all(jobs, tasks, urls, make_box, log, budget, deadline):
    """One worker per model server."""
    it, lock = iter(jobs), threading.Lock()
    def worker(url):
        while True:
            with lock: job = next(it, None)
            if job is None: return
            if time.time() > deadline: log("run_end", **job, outcome="not_started", passed=None, actions=None); continue
            run_one(job, tasks[job["task"]], url, make_box, log, budget)
    with ThreadPoolExecutor(len(urls)) as ex:
        list(ex.map(worker, urls))

def internet_reachable():
    for host in (("1.1.1.1", 443), ("8.8.8.8", 53), ("pypi.org", 443)):
        try:
            socket.create_connection(host, timeout=4).close(); return True
        except OSError: pass
    return False
