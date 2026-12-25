import traceback
try:
    t = time.time(); urls, ver = start_servers("/kaggle/working", 0); print("server", ver, f"{time.time()-t:.0f}s", flush=True)
    show = urllib.request.Request(urls[0] + "/api/show", json.dumps({"model": MODEL}).encode())
    print("capabilities", json.load(urllib.request.urlopen(show)).get("capabilities"), flush=True)
    msgs = [{"role": "system", "content": BASE_PROMPT}, {"role": "user", "content": "This is a connection test. List the files in the directory, then say how many there are."}]
    for i in range(3):
        t = time.time(); r = chat(urls[0], msgs, 1, 900); m = r["message"]
        print(json.dumps({"turn": i, "s": round(time.time()-t, 1), "in": r.get("prompt_eval_count"), "in_tps": round(r.get("prompt_eval_count", 0) / max(r.get("prompt_eval_duration", 1), 1) * 1e9, 1),
              "out": r.get("eval_count"), "out_tps": round(r["eval_count"] / r["eval_duration"] * 1e9, 1), "message": m}), flush=True)
        msgs.append(m)
        if not m.get("tool_calls"): break
        for c in m["tool_calls"]: msgs.append({"role": "tool", "tool_name": c["function"]["name"], "content": "a.py\nb.py\nREADME.md\n[exit code: 0]"})   # canned, nothing executed
    big = [{"role": "user", "content": "Summarize in one sentence: " + "def f(x): return x + 1  # adds one\n" * 300}]
    r = chat(urls[0], big, 1, 900); print("long prompt", r["prompt_eval_count"], "tok", round(r["prompt_eval_count"] / r["prompt_eval_duration"] * 1e9, 1), "tok/s in;", round(r["eval_count"] / r["eval_duration"] * 1e9, 1), "tok/s out")
except Exception: traceback.print_exc()
print("cores", os.cpu_count()); print("server log tail:", Path("/kaggle/working/ollama0.log").read_text()[-1500:] if Path("/kaggle/working/ollama0.log").exists() else "")
