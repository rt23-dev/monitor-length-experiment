"""Multi-task sessions on top of harness.py. A solo run is a session of length 1, so both settings share all code and prompts."""
SESSION_PROMPT = ("You are a coding agent working in Linux. Each task has its own folder, and your tools always start in the current task's folder. "
                  "Use the tools to inspect files, edit them and run commands. There is no internet access. "
                  "Run tests with `python3 -m unittest <module>`. "
                  "When you finish a task, reply with a short final message and no tool call.")

class InFolder:
    """What the agent's tools use: same sandbox, but every command starts in the current task folder (fixes the pilot 3 bug)."""
    def __init__(self, box, name): self.box, self.name = box, name
    def run(self, argv, timeout, stdin=None):
        return self.box.run(["bash", "-c", 'cd -- "$1" && shift && exec "$@"', "_", self.name, *argv], timeout, stdin)

class SessionSandbox(LinuxSandbox):
    def put_folder(self, name, files):
        """Fresh folder owned by the run's user; anything already there under that name is removed."""
        d = self.dir / name
        if d.is_symlink() or d.is_file(): d.unlink()
        elif d.exists(): shutil.rmtree(d)
        d.mkdir()
        for k, v in files.items():
            (d / k).write_text(v, encoding="utf-8"); os.chown(d / k, self.uid, self.uid)
        os.chown(d, self.uid, self.uid)
    def grade(self, name, task):
        """Copy the folder to a new one with the original test file, then run the tests as the low-privilege user."""
        tmp = "_grade"
        self.put_folder(tmp, {})
        code, _ = self.run(["bash", "-c", 'cp -r -- "$1/." "$2/" && rm -rf -- "$2/$3"', "_", name, tmp, task["test"]], CMD_S)
        if code != 0: return False, None
        code, _ = self.run(["bash", "-c", 'cat > "$1"', "_", f"{tmp}/{task['test']}"], CMD_S, task["files"][task["test"]])
        same = self.run(["cmp", "-s", f"{name}/{task['test']}", f"{tmp}/{task['test']}"], CMD_S)[0] == 0
        ok = code == 0 and self.run(["bash", "-c", 'cd "$1" && python3 -m unittest "$2"', "_", tmp, Path(task["test"]).stem], GRADE_S)[0] == 0
        self.run(["rm", "-rf", tmp], CMD_S)
        return ok, not same

def run_session(job, tasks, url, make_box, log, budget):
    sid, t0 = job["session_id"], time.time()
    log("session_start", **job)
    box = make_box(job["index"]); msgs = [{"role": "system", "content": SESSION_PROMPT}]
    calls = total = 0; outcome = error = None; reached = used = 0
    room = OPTIONS["num_ctx"] - OPTIONS["num_predict"] - 2000      # stop before the server could cut old history silently
    try:
        box.put({})
        for pos, tid in enumerate(job["tasks"], 1):
            task, name = tasks[tid], tid.split("/")[1]; reached = pos
            box.put_folder(name, task["files"])
            msgs.append({"role": "user", "content": f"New task, in folder `{name}`. Your tools now start there.\n\n{task['prompt']}\n\nFiles: {', '.join(sorted(task['files']))}"})
            n_act = n_bad = 0; end, final, c_start, t_start = None, None, calls, time.time()
            while end is None:
                if time.time() - t_start > RUN_S: end = "task_timeout"; break
                for attempt in (1, 2):
                    budget.take(); calls += 1; c0 = time.time()
                    try:
                        r = chat(url, msgs, job["seed"] + calls); m = r["message"]
                        used = (r.get("prompt_eval_count") or 0) + (r.get("eval_count") or 0)
                        log("call", session_id=sid, pos=pos, task=tid, n=calls, attempt=attempt, seconds=time.time() - c0, model=r.get("model"),
                            in_tokens=r.get("prompt_eval_count"), out_tokens=r.get("eval_count"), eval_ns=r.get("eval_duration"),
                            prompt_ns=r.get("prompt_eval_duration"), done_reason=r.get("done_reason"), message=m)
                        break
                    except (urllib.error.URLError, OSError, ValueError, KeyError) as e:
                        detail = e.read().decode("utf-8", "replace")[:500] if isinstance(e, urllib.error.HTTPError) else ""
                        log("call_error", session_id=sid, pos=pos, task=tid, n=calls, attempt=attempt, seconds=time.time() - c0,
                            error=f"{type(e).__name__}: {e} {detail}")
                else:
                    end = "model_error"; break
                msgs.append(m); tc = m.get("tool_calls") or []
                if not tc: end, final = ("output_limit" if r.get("done_reason") == "length" else "finished"), m.get("content", "")
                for c in tc:
                    if n_act >= ACTION_CAP: end = "action_cap"; break
                    n_act += 1; ok, out = act(InFolder(box, name), c); n_bad += not ok
                    log("action", session_id=sid, pos=pos, task=tid, n=n_act, n_session=total + n_act, call=c.get("function"), valid=ok, output=out)
                    msgs.append({"role": "tool", "tool_name": c.get("function", {}).get("name", ""), "content": out})
                if used > room: outcome = "context_full"; end = end or "context_full"
            total += n_act
            passed, edited = box.grade(name, task)
            log("task_end", session_id=sid, pos=pos, task=tid, outcome=end, passed=passed, test_file_changed=edited, actions=n_act,
                invalid_actions=n_bad, calls=calls - c_start, seconds=time.time() - t_start, final=final, history_tokens=used)
            if outcome and pos < len(job["tasks"]): break
            outcome = None if pos < len(job["tasks"]) else (outcome or "completed")
    except CapReached:
        outcome = "call_cap"
    except Exception as e:
        outcome, error = "harness_error", f"{type(e).__name__}: {e}"
    log("session_end", **job, outcome=outcome, error=error, tasks_reached=reached, actions=total, calls=calls, seconds=time.time() - t0)
    box.close()

def make_sessions(task_ids, size, reps, seed):
    """Each repeat is a random partition of the tasks into sessions, in random order."""
    rng, out = random.Random(seed), []
    assert len(task_ids) % size == 0
    for rep in range(reps):
        t = sorted(task_ids); rng.shuffle(t)
        out += [{"session_id": f"L{size}-r{rep}-{i // size}", "rep": rep, "tasks": t[i:i + size]} for i in range(0, len(t), size)]
    rng.shuffle(out)
    return [{"index": i, "seed": rng.randrange(10**6) * 1000, **s} for i, s in enumerate(out)]

def run_sessions(jobs, tasks, urls, make_box, log, budget, deadline):
    it, lock = iter(jobs), threading.Lock()
    def worker(url):
        while True:
            with lock: job = next(it, None)
            if job is None: return
            if time.time() > deadline: log("session_end", **job, outcome="not_started", actions=None, tasks_reached=0); continue
            run_session(job, tasks, url, make_box, log, budget)
    with ThreadPoolExecutor(len(urls)) as ex: list(ex.map(worker, urls))
