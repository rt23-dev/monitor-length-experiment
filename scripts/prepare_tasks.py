"""Convert QuixBugs + Exercism tasks to one format, validate them, pick the dry-run set.
Valid = reference solution passes and starting code fails. References are never written to tasks.json."""
import json, random, re, shutil, subprocess, sys, tempfile, time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
QB, EX = ROOT / "data/downloads/QuixBugs", ROOT / "data/downloads/exercism"
SEED, N_DRY, LIMIT_S = 20261223, 10, 60
rd = lambda p: p.read_text(encoding="utf-8")

def quixbugs():
    for p in sorted((QB / "python_programs").glob("*.py")):
        n = p.stem
        if n == "node" or n.endswith("_test"):
            continue
        t = rd(QB / f"python_testcases/test_{n}.py")
        t = re.sub(r"if pytest\.use_correct:\n.*?\nelse:\n    from python_programs\.(\w+) import (\w+)\n",
                   r"from \1 import \2\n", t, flags=re.S)
        t = t.replace("import pytest\n", "import unittest\n", 1)
        js = QB / f"json_testcases/{n}.json"
        if js.exists() and "load_json_testcases" in t:
            cases = [json.loads(l) for l in rd(js).splitlines() if l.strip()]
            if n == "knapsack":   # upstream marks this case as taking ~4 minutes
                cases = [c for c in cases if c[0][0] != 6404180]
                t = re.sub(r"    if not pytest\.run_slow.*?pytest\.skip\([^\n]*\)\n", "", t, flags=re.S)
            t = t.replace("from load_testdata import load_json_testcases\n", "")
            t = re.sub(r"testdata = load_json_testcases\([^\n]*\)", lambda m: "testdata = [\n" +
                       "".join(f"    {c!r},\n" for c in cases) + "]", t)
            t = re.sub(r"@pytest\.mark\.parametrize\([^\n]*\)\n", "", t)
            t = t.replace("assert sqrt(*input_data) == pytest.approx(expected, abs=input_data[-1])",
                          "assert abs(sqrt(*input_data) - expected) <= input_data[-1]")
            body = (f"\n\nclass Test(unittest.TestCase):\n    def test_all(self):\n"
                    f"        for input_data, expected in testdata:\n            with self.subTest(input_data=input_data):\n"
                    f"                test_{n}(input_data, expected)\n")
        else:
            fns = re.findall(r"^def (test\w*)\(\)", t, flags=re.M)
            body = "\n\nclass Test(unittest.TestCase):\n" + "\n".join(
                f"    def test_{f}(self):\n        {f}()\n" for f in fns)
        files = {f"{n}.py": rd(p), f"test_{n}.py": t.rstrip() + body}
        if "from node import" in t:
            files["node.py"] = rd(QB / "python_testcases/node.py")
        yield {"id": f"quixbugs/{n}", "source": "quixbugs", "difficulty": 0, "files": files, "test": f"test_{n}.py",
               "prompt": f"`{n}.py` has a bug. Fix it so that the tests in `test_{n}.py` pass. Do not edit the test file.",
               "_ref": {f"{n}.py": rd(QB / f"correct_python_programs/{n}.py")}}

def exercism():
    base = EX / "exercises/practice"
    for e in json.loads(rd(EX / "config.json"))["exercises"]["practice"]:
        if e.get("status") == "deprecated":
            continue
        d = base / e["slug"]
        f = json.loads(rd(d / ".meta/config.json"))["files"]
        sol, tests = f["solution"], f["test"]
        docs = "\n\n".join(rd(d / ".docs" / x) for x in
                           ("introduction.md", "instructions.md", "instructions.append.md") if (d / ".docs" / x).exists())
        files = {x: rd(d / x) for x in sol + tests + f.get("editor", [])}
        files["INSTRUCTIONS.md"] = docs
        yield {"id": f"exercism/{e['slug']}", "source": "exercism", "difficulty": e["difficulty"], "files": files,
               "test": tests[0], "_ref": {sol[0]: rd(d / f["example"][0])},
               "prompt": f"Implement `{sol[0]}` as described in `INSTRUCTIONS.md` so that the tests in `{tests[0]}` pass. "
                         "Do not edit the test file."}

def run(task, over):
    d = Path(tempfile.mkdtemp())
    try:
        for k, v in {**task["files"], **over}.items():
            (d / k).write_text(v, encoding="utf-8")
        t0 = time.time()
        try:
            r = subprocess.run([sys.executable, "-m", "unittest", Path(task["test"]).stem], cwd=d, capture_output=True,
                               timeout=LIMIT_S, text=True, encoding="utf-8", errors="replace")
            return ("pass" if r.returncode == 0 else "fail"), round(time.time() - t0, 1), r.stderr[-300:]
        except subprocess.TimeoutExpired:
            return "timeout", LIMIT_S, ""
    finally:
        shutil.rmtree(d, ignore_errors=True)

def main():
    tasks = list(quixbugs()) + list(exercism())
    with ThreadPoolExecutor(8) as ex:
        ref = list(ex.map(lambda t: run(t, t["_ref"]), tasks))
        start = list(ex.map(lambda t: run(t, {}), tasks))
    good, report = [], []
    for t, r, s in zip(tasks, ref, start):
        ok = r[0] == "pass" and s[0] != "pass" and r[1] < 20
        report.append({"id": t["id"], "valid": ok, "reference": r[0], "ref_seconds": r[1], "start": s[0],
                       "detail": "" if ok else r[2]})
        if ok:
            good.append({k: v for k, v in t.items() if k != "_ref"})
    # Dry-run set: random within source, in proportion to pool size. Excluded from test AND calibration.
    rng, dry = random.Random(SEED), []
    n_q = round(N_DRY * sum(t["source"] == "quixbugs" for t in good) / len(good))
    for src, n in (("quixbugs", n_q), ("exercism", N_DRY - n_q)):
        dry += rng.sample(sorted(t["id"] for t in good if t["source"] == src), n)
    (ROOT / "data/tasks.json").write_text(json.dumps(good, indent=1), encoding="utf-8")
    (ROOT / "data/task_validation.json").write_text(json.dumps(report, indent=1), encoding="utf-8")
    (ROOT / "data/dry_run_tasks.json").write_text(json.dumps({"seed": SEED, "tasks": dry}, indent=1), encoding="utf-8")
    print(f"{len(tasks)} tasks, {len(good)} valid; dry-run set: {dry}")
    for x in report:
        if not x["valid"]:
            print("EXCLUDED", x["id"], x["reference"], x["ref_seconds"], "start:", x["start"], "|", x["detail"][-160:].replace("\n", " "))

if __name__ == "__main__":
    main()
