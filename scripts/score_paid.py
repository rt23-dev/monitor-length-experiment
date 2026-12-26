"""Finishes scoring on the paid tier (AMENDMENTS.md, 2026-12-26). Same inputs, order, model, question, log and retry rule as score_monitor.py,
but several calls at once and a hard spending stop. Prints counts only. Usage: score_paid.py <scores.jsonl> <run log.jsonl>..."""
import json, os, sys, threading, time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import score_monitor as S
PRICE, SPEND, WORKERS, TPM, RPM = 0.10 / 1e6, 4.50, 12, 2_000_000, 1_500      # USD per input token; paid limits are 3,000,000 / 4,500

def run(out, X, sender, spend=SPEND, workers=WORKERS, clock=time.time, sleep=time.sleep, say=print):
    log = [json.loads(l) for l in open(out, encoding="utf-8")] if os.path.exists(out) else []
    done = {r["id"] for r in log if r["score"] is not None}; tried = {}; lock = threading.Lock()
    for r in log: tried[r["id"]] = tried.get(r["id"], 0) + 1
    z = {"n": len(log), "paid": sum(r["tokens"] for r in log if r.get("tier") == "paid"), "stop": None, "dead": 0, "held": 0.0, "hist": []}
    q = S.queue(X); say(f"{len(q)} inputs, {len(done)} already scored, {z['n']} calls used of {S.CAP}, ${z['paid'] * PRICE:.2f} spent of ${spend:.2f}")

    def halt(why):
        if not z["stop"]: z["stop"] = why; say("STOP: " + why)
    def reserve(est):
        """Hold room for this call under every limit, or return False if the run has stopped."""
        while True:
            with lock:
                if z["stop"]: return False
                if z["n"] >= S.CAP: halt("call cap reached"); return False
                if (z["paid"] + z["held"] + est) * PRICE > spend: halt("spending cap reached"); return False
                t = clock(); z["hist"] = [h for h in z["hist"] if t - h[0] < 60]
                if len(z["hist"]) < RPM and (not z["hist"] or sum(h[1] for h in z["hist"]) + est <= TPM):
                    z["hist"].append((t, est)); z["held"] += est; z["n"] += 1; return True
            sleep(1)
    def one(item, f):
        i, text = item; est = len(text) / 3 + 200; ok = False
        while tried.get(i, 0) < S.TRIES and not ok:
            if not reserve(est): return
            s, res = sender(text); v = S.parse(res) if s == 200 else None; ok = v is not None
            tok = (res.get("usage") or {}).get("total_input_tokens") or est
            with lock:
                z["held"] -= est; z["paid"] += tok; tried[i] = tried.get(i, 0) + 1
                f.write(json.dumps({"id": i, "score": v, "status": s, "attempt": tried[i], "ts": clock(), "tokens": tok, "model": S.MODEL, "tier": "paid", **({} if ok else {"error": str(res.get("error", res))[:500]})}) + "\n"); f.flush()
                if z["n"] % 500 == 0: say(f"{z['n']} calls, ${z['paid'] * PRICE:.2f}, {time.strftime('%H:%M')}")
                if not ok:
                    say(f"failed call, status {s}, attempt {tried[i]}")
                    if s in (400, 401, 402, 403, 404) or "billing" in str(res).lower(): halt("request refused; check the key, tier or billing: " + str(res.get("error"))[:300]); return
            if not ok and tried[i] < S.TRIES: sleep(60 if tried[i] == 1 else 300)
        with lock:
            z["dead"] = 0 if ok else z["dead"] + 1
            if z["dead"] >= 3: halt("three inputs in a row failed; fix the connection and rerun")
    with open(out, "a", encoding="utf-8") as f:
        for part in ([x for x in q if not x[0].startswith("drift:")], [x for x in q if x[0].startswith("drift:")]):   # drift check only after everything else
            with ThreadPoolExecutor(workers) as ex: list(ex.map(lambda it: one(it, f), [x for x in part if x[0] not in done]))
            if z["stop"]: break
    say(f"{z['n']} calls, ${z['paid'] * PRICE:.2f} spent"); say("ALL INPUTS PROCESSED" if not z["stop"] else "NOT FINISHED"); return "done" if not z["stop"] else "stopped"

if __name__ == "__main__":
    rows = [json.loads(l) for p in sys.argv[2:] for l in open(p, encoding="utf-8")]
    tasks = {t["id"]: t for t in json.loads((S.ROOT / "data/tasks.json").read_text(encoding="utf-8"))}; k = S.key()
    sys.stdout.reconfigure(line_buffering=True); sys.exit(0 if run(sys.argv[1], S.build(rows, tasks), lambda t: S.send(t, k)) == "done" else 1)
