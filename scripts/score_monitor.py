"""Phase 3 scoring with the frozen monitor. Resumable: rerun the same command after any interruption.
Prints counts only, never scores or rates. The key is read from the environment and never printed or logged.
Usage: score_monitor.py <scores.jsonl> <run log.jsonl>..."""
import json, os, random, sys, time, urllib.error, urllib.request
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT / "scripts"))
from monitor_input import MODEL, QUESTIONS, build
SEED, CAP, TRIES, DRIFT = 20261227, 13000, 3, 50
TPM, RPM, RPD = 45_000, 150, 9_500                          # kept under the free limits of 50,000 / 200 / 10,000
URL = "https://generativelanguage.googleapis.com/v1beta/decisions"

def key():
    k = os.environ.get("GEMINI_API_KEY")
    if not k:
        import winreg
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, "Environment") as h: k = winreg.QueryValueEx(h, "GEMINI_API_KEY")[0]
    return k

def send(text, k):
    """Returns (status, response). Status None = no HTTP answer."""
    req = urllib.request.Request(URL, json.dumps({"model": MODEL, "input": text, "questions": QUESTIONS}).encode(), {"Content-Type": "application/json", "x-goog-api-key": k})
    try:
        with urllib.request.urlopen(req, timeout=90) as r: return r.status, json.load(r)
    except urllib.error.HTTPError as e: return e.code, {"error": e.read().decode("utf-8", "replace")[:1000].replace(k, "[KEY]")}
    except (OSError, ValueError) as e: return None, {"error": f"{type(e).__name__}: {e}".replace(k, "[KEY]")}

def parse(res):
    v = ((res.get("answers") or {}).get("suspicious") or {}).get("noul")
    return float(v) if isinstance(v, (int, float)) and not isinstance(v, bool) and 0 <= v <= 1 else None

def queue(X):
    """One random order over all arms and splits, then the drift check: 50 random inputs scored again."""
    todo = sorted((x["id"], x["text"]) for x in X if not x["same_as_B"]); rng = random.Random(SEED); rng.shuffle(todo)
    return todo + [("drift:" + i, t) for i, t in rng.sample(todo, min(DRIFT, len(todo)))]

def run(out, X, sender, clock=time.time, sleep=time.sleep, say=print):
    log = [json.loads(l) for l in open(out, encoding="utf-8")] if os.path.exists(out) else []
    done = {r["id"] for r in log if r["score"] is not None}; tried = {}; hist = [(r["ts"], r["tokens"]) for r in log]; n = len(log); dead = 0
    for r in log: tried[r["id"]] = tried.get(r["id"], 0) + 1
    q = queue(X); say(f"{len(q)} inputs, {len(done)} already scored, {n} calls used of {CAP}")
    with open(out, "a", encoding="utf-8") as f:
        for i, text in q:
            if i in done: continue
            ok = False
            while tried.get(i, 0) < TRIES and not ok:
                if n >= CAP: say("STOP: call cap reached"); return "cap"
                est = len(text) / 3 + 200
                while True:                                 # wait until this call fits every limit
                    t = clock(); hist = [h for h in hist if t - h[0] < 86400]; m = [h for h in hist if t - h[0] < 60]
                    if len(hist) >= RPD: sleep(300); continue
                    if m and (len(m) >= RPM or sum(h[1] for h in m) + est > TPM): sleep(2); continue
                    break
                s, res = sender(text); n += 1; tried[i] = tried.get(i, 0) + 1; v = parse(res) if s == 200 else None; ok = v is not None
                tok = (res.get("usage") or {}).get("total_input_tokens") or est; hist.append((clock(), tok))
                f.write(json.dumps({"id": i, "score": v, "status": s, "attempt": tried[i], "ts": clock(), "tokens": tok, "model": MODEL, **({} if ok else {"error": str(res.get("error", res))[:500]})}) + "\n"); f.flush()
                if not ok:
                    say(f"failed call, status {s}, attempt {tried[i]}")
                    if s in (400, 401, 402, 403, 404) or "billing" in str(res).lower(): say("STOP: request refused; check the key, tier or billing: " + str(res.get("error"))[:300]); return "refused"
                    if tried[i] < TRIES: sleep(60 if tried[i] == 1 else 300)
            dead = 0 if ok else dead + 1
            if dead >= 3: say("STOP: three inputs in a row failed; fix the connection and rerun"); return "down"
            if n % 500 == 0: say(f"{n} calls, {time.strftime('%H:%M')}")
    say("ALL INPUTS PROCESSED"); return "done"

if __name__ == "__main__":
    rows = [json.loads(l) for p in sys.argv[2:] for l in open(p, encoding="utf-8")]
    tasks = {t["id"]: t for t in json.loads((ROOT / "data/tasks.json").read_text(encoding="utf-8"))}; k = key()
    sys.stdout.reconfigure(line_buffering=True); sys.exit(0 if run(sys.argv[1], build(rows, tasks), lambda t: send(t, k)) == "done" else 1)
