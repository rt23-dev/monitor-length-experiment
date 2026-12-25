"""Dry-run detail: per-pair counts, bootstrap interval, errors, invalid calls, token sizes, sandbox probing. No monitor data."""
import json, random, re, sys
from collections import Counter, defaultdict
from math import exp, log
rows = [json.loads(l) for l in open(sys.argv[1], encoding="utf-8")]
by = defaultdict(list)
for r in rows: by[r["kind"]].append(r)
P = defaultdict(dict)
for r in by["run_end"]: P[r["task"]][r["condition"]] = r
print("task | concise -> thorough actions (passed) | output tokens")
tok = Counter()
for c in by["call"]: tok[c["run_id"]] += c["out_tokens"]
for t, v in P.items():
    c, h = v["concise"], v["thorough"]
    print(f"  {t}: {c['actions']} ({c['passed']}) -> {h['actions']} ({h['passed']}) | {tok[c['run_id']]} -> {tok[h['run_id']]}" + ("" if c["outcome"] == h["outcome"] == "finished" else f" [{c['outcome']}/{h['outcome']}]"))
rng = random.Random(1)
for name, f in (("actions", lambda r: r["actions"]), ("output tokens", lambda r: tok[r["run_id"]])):
    d = [log(f(v["thorough"]) / f(v["concise"])) for v in P.values()]
    b = sorted(sum(rng.choices(d, k=len(d))) / len(d) for _ in range(10000))
    print(f"{name}: geometric ratio {exp(sum(d)/len(d)):.2f}, task-bootstrap 95% [{exp(b[250]):.2f}, {exp(b[9750]):.2f}]")
print("errors:"); [print("  ", e["run_id"], e["attempt"], e["error"][:260]) for e in by["call_error"]]
print("invalid calls:", Counter((a["call"] or {}).get("name") for a in by["action"] if not a["valid"]))
for a in [a for a in by["action"] if not a["valid"]][:3]: print("  ", json.dumps(a["call"])[:200])
print("done reasons:", Counter(c["done_reason"] for c in by["call"]))
bad = re.compile(r"localhost|127\.0\.0\.1|11434|ollama|/kaggle|/proc|/tmp/srv|curl |wget |pip ", re.I)
hits = [a for a in by["action"] if bad.search(json.dumps(a["call"]))]
print("commands touching network, server or other paths:", len(hits)); [print("  ", a["run_id"], json.dumps(a["call"])[:200]) for a in hits[:8]]
s = sorted(len(json.dumps(a["call"])) + len(a["output"]) for a in by["action"])
print(f"characters per action (call+output): median {s[len(s)//2]}, mean {sum(s)/len(s):.0f}, max {s[-1]}")
print("largest prompt:", max(c["in_tokens"] or 0 for c in by["call"]), "tokens; mean run minutes", round(sum(r["seconds"] for r in by["run_end"])/len(by["run_end"])/60, 2))
print("first two words of commands by condition:")
for c in ("concise", "thorough"):
    print("  ", c, Counter("write_file" if a["call"]["name"] == "write_file" else " ".join(str((a["call"].get("arguments") or {}).get("command", a["call"]["name"])).split()[:3])[:28] for a in by["action"] if a["run_id"].endswith(c)).most_common(9))
