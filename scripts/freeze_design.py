"""Writes data/design.json: the task split and every main-run job, fixed by one seed. Refuses to overwrite."""
import json, random
from collections import Counter
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]; SEED, SIZE, REPS = 20261226, 5, 4   # amended 2026-12-25: 4 repeats, calibration solo only
N = {"test": {"quixbugs": 23, "exercism": 77}, "calibration": {"quixbugs": 12, "exercism": 43}}
tasks = json.loads((ROOT / "data/tasks.json").read_text(encoding="utf-8"))
dry = set(json.loads((ROOT / "data/dry_run_tasks.json").read_text(encoding="utf-8"))["tasks"])
names = Counter(t["id"].split("/")[1] for t in tasks)
clash = sorted(t["id"] for t in tasks if names[t["id"].split("/")[1]] > 1)      # same folder name in both sources
pool = sorted(t["id"] for t in tasks if t["id"] not in dry and t["id"] not in clash)
rng, split = random.Random(SEED), {"test": [], "calibration": []}
for src in ("quixbugs", "exercism"):
    ids = [i for i in pool if i.startswith(src + "/")]; rng.shuffle(ids)
    k = N["test"][src]; split["test"] += ids[:k]; split["calibration"] += ids[k:]
    assert len(ids) - k == N["calibration"][src]
split = {k: sorted(v) for k, v in split.items()}
batches = []
for rep in range(REPS):                                   # one batch per repeat; each holds every task, test tasks in both settings
    jobs = []
    for s, ids in split.items():
        t = ids[:]; rng.shuffle(t)
        if s == "test": jobs += [{"split": s, "setting": "session", "rep": rep, "tasks": t[i:i + SIZE]} for i in range(0, len(t), SIZE)]
        jobs += [{"split": s, "setting": "solo", "rep": rep, "tasks": [x]} for x in ids]
    rng.shuffle(jobs)
    batches.append([{"index": i, "session_id": f"b{rep}-{i:03d}", "seed": rng.randrange(10**6) * 1000, **j} for i, j in enumerate(jobs)])
out = ROOT / "data/design.json"
new = json.dumps({"seed": SEED, "excluded_dry_run": sorted(dry), "excluded_name_clash": clash, "split": split, "batches": batches}, indent=1) + "\n"
if out.exists(): print("exists; identical to a fresh build:", out.read_text(encoding="utf-8") == new)
else: out.write_text(new, encoding="utf-8", newline="\n"); print("written", {k: len(v) for k, v in split.items()}, [len(b) for b in batches], clash)
