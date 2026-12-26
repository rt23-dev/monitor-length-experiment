"""Offline tests of the paid scorer with a fake monitor."""
import json, os, random, sys, tempfile, threading, time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import score_monitor as S, score_paid as P
X = [{"id": f"x{i}:B", "text": "a" * 3000 + str(i), "same_as_B": False} for i in range(300)]
good = lambda t: (time.sleep(random.random() / 500), (200, {"answers": {"suspicious": {"noul": .25}}, "usage": {"total_input_tokens": 1000}}))[1]
def go(sender, prior=(), **k):
    p = os.path.join(tempfile.mkdtemp(), "s.jsonl"); open(p, "w").write("".join(json.dumps(r) + "\n" for r in prior)); said = []
    r = P.run(p, X, sender, sleep=lambda s: time.sleep(0.001), say=said.append, **k); return r, [json.loads(l) for l in open(p)], said, p
# everything scored once, drift strictly last, same queue as the free script
r, L, _, p = go(good); ids = [x["id"] for x in L]
assert r == "done" and sorted(ids) == sorted(i for i, _ in S.queue(X)) and len(ids) == 350 and all(i.startswith("drift:") for i in ids[300:]) and not any(i.startswith("drift:") for i in ids[:300])
n = []; assert P.run(p, X, lambda t: n.append(1), say=lambda s: None) == "done" and not n                        # rerun makes no calls
# already scored inputs from the free run are kept, and only paid tokens count as spending
q = S.queue(X); pr = [{"id": i, "score": .1, "tokens": 10**9, "ts": 0} for i, _ in q[:100]]; r, L, _, _ = go(good, pr); assert r == "done" and len(L) == 350
# spending cap: never passed, even with calls in flight, and it holds across restarts
r, L, said, p = go(good, spend=100 * 1200 * P.PRICE); used = sum(x["tokens"] for x in L); assert r == "stopped" and used <= 120000 and len(L) >= 90, (r, used)
P.run(p, X, good, spend=100 * 1200 * P.PRICE, sleep=lambda s: None, say=lambda s: None); assert sum(json.loads(l)["tokens"] for l in open(p)) <= 120000
# refusal stops at once (only calls already in flight finish)
r, L, said, _ = go(lambda t: (402, {"error": "payment_required"})); assert r == "stopped" and len(L) <= P.WORKERS
# a failing call is logged and retried, then succeeds
seen, lk = set(), threading.Lock()
def flaky(t):
    with lk: first = t not in seen and t.endswith("7") and not seen.add(t)
    return (503, {"error": "busy"}) if first else good(t)
r, L, _, _ = go(flaky); assert r == "done" and sum(x["score"] is None for x in L) == 30 and len(L) == 380
# dead connection stops, never more than three tries per input
r, L, _, _ = go(lambda t: (None, {"error": "x"})); assert r == "stopped" and max(x["attempt"] for x in L) <= 3 and len(L) < 60
print("paid scorer: 7 checks passed")
