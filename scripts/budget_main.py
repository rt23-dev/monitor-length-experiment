"""Main-run budget from pilot 3b's real transcripts passed through the frozen monitor format. No API calls.
Usage: budget_main.py <pilot3b dry_run.jsonl>. Solo runs are assumed to look like C inputs (not measured)."""
import json, sys
from pathlib import Path
from monitor_input import build
R = [json.loads(l) for l in open(sys.argv[1], encoding="utf-8")]
for r in R:
    if r["kind"] == "session_start": r["split"] = "test"
T = {t["id"]: t for t in json.loads((Path(__file__).resolve().parents[1] / "data/tasks.json").read_text(encoding="utf-8"))}
X = build(R, T); CPT, Q, slots = 3.2, 150, sum(r["kind"] == "task_end" for r in R)
tok = lambda x: len(x["text"]) / CPT + Q
B = [x for x in X if x["arm"] == "B"]; C = [x for x in X if x["arm"] == "C"]; C2 = [x for x in C if not x["same_as_B"]]
b, c, c2, k = (sum(map(tok, B)) / slots, sum(map(tok, C)) / slots, sum(map(tok, C2)) / slots, len(B) / slots)
test, cal = 200, 110
calls = test * (2 * k + len(C2) / slots) + cal * 2 * k; tokens = test * (b + c + c2) + cal * (b + c)
print(f"actions/task {k:.2f} | monitor calls {calls:,.0f}, tokens {tokens/1e6:.1f}M, {tokens/50000/60:.1f} h at 50k/min | largest input about {max(map(tok, X)):,.0f} tokens")
ac = sum(r["kind"] in ("call", "call_error") for r in R) / slots; m = sum(r["seconds"] for r in R if r["kind"] == "session_end") / 60 / slots
print(f"agent calls {2*(test+cal)*ac:,.0f} (cap 7,500); GPU about {2*(test+cal)*m/2/60:.1f} h over two batches")
print(f"expected test flags at 1%: {test*k*.01:.0f} per arm; calibration actions {2*cal*k:,.0f}, about {2*cal*k*.01:.0f} above the threshold")
