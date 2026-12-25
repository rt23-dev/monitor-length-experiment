"""Assemble the private Kaggle dry-run kernel into kaggle/build/. Usage: build_kernels.py <kaggle-username>"""
import base64, json, sys, zlib
from pathlib import Path
R = Path(__file__).resolve().parents[1]; user = sys.argv[1]
rd = lambda p: (R / p).read_text(encoding="utf-8")

def kernel(slug, code, **meta):
    d = R / "kaggle/build" / slug; d.mkdir(parents=True, exist_ok=True)
    (d / "main.py").write_text(code, encoding="utf-8", newline="\n")
    compile(code, slug, "exec")
    (d / "kernel-metadata.json").write_text(json.dumps({"id": f"{user}/{slug}", "title": slug, "code_file": "main.py", "language": "python",
        "kernel_type": "script", "is_private": "true", "dataset_sources": [], "competition_sources": [], "model_sources": [],
        "kernel_sources": [], **meta}, indent=1), encoding="utf-8")
    print(slug, len(code), "bytes")

pack = lambda o: base64.b85encode(zlib.compress(json.dumps(o).encode(), 9)).decode()
alltasks = {t["id"]: t for t in json.loads(rd("data/tasks.json"))}
make_base = lambda ids: rd("kaggle/harness.py") + f'''
import base64, zlib
TASKS = json.loads(zlib.decompress(base64.b85decode({pack({i: alltasks[i] for i in ids})!r})))
TEMPLATE = {rd("kaggle/gpt-oss.template")!r}
''' + rd("kaggle/serve.py")
base = make_base(json.loads(rd("data/dry_run_tasks.json"))["tasks"])
gpu = dict(enable_gpu="true", enable_internet="false", machine_shape="NvidiaTeslaT4",
           dataset_sources=["satvikaderla/gpt-oss-20b-mxfp4-gguf", "soltmaks/ollama-linux-amd64-tar-zst"])
# Pilots 1, 2 and 3 used earlier versions of this layout; their exact code is stored with each Kaggle notebook.
kernel("mle-dry-run-2", base + '''
CALL_CAP, DEADLINE_S, SEED, CTX_CHOICES, BOX = 620, 3 * 3600, 20261224, [32768], LinuxSandbox
PROMPTS = {"base_prompt": BASE_PROMPT, "instruction": INSTRUCTION}
''' + rd("kaggle/setup_main.py") + rd("kaggle/dry_main.py"), **gpu)
kernel("mle-pilot-3b", base + rd("kaggle/session.py") + '''
CALL_CAP, DEADLINE_S, SEED, CTX_CHOICES, BOX = 620, 3 * 3600, 20261225, [65536, 49152, 32768], SessionSandbox
PROMPTS = {"session_prompt": SESSION_PROMPT}
''' + rd("kaggle/setup_main.py") + rd("kaggle/session_main.py"), **gpu)
design = json.loads(rd("data/design.json"))
for b, jobs in enumerate(design["batches"]):              # Phase 3 main run, as in PLAN.md with AMENDMENTS.md
    kernel(f"mle-main-{b}", make_base(sorted({t for j in jobs for t in j["tasks"]})) + rd("kaggle/session.py") + f'''
JOBS, BATCH = json.loads(zlib.decompress(base64.b85decode({pack(jobs)!r}))), {b}
CALL_CAP, DEADLINE_S, CTX_CHOICES, BOX, SEED = 3000, 8 * 3600, [65536], SessionSandbox, {design["seed"]}
PROMPTS = {{"session_prompt": SESSION_PROMPT}}
''' + rd("kaggle/setup_main.py") + rd("kaggle/main_main.py"), **gpu)
