# Shared kernel setup: internet OFF, 2x T4, sandbox self-check. No monitor.
import platform
LOGS = Path("/kaggle/working/logs"); LOGS.mkdir(exist_ok=True); LOGS.chmod(0o700)
log = Log(LOGS / "dry_run.jsonl")

def sh(*a, **k): return subprocess.run(a, capture_output=True, text=True, **k)
def stop(msg): log("abort", reason=msg); print("ABORT:", msg); sys.exit(1)

if internet_reachable(): stop("internet is reachable; refusing to run model-written commands")
if os.getuid() != 0: stop("not root: cannot drop to a separate user")
for tool in ("setpriv", "unshare", "bash"):
    if not shutil.which(tool): stop(f"{tool} missing")

gpus = []
if shutil.which("nvidia-smi"):
    gpus = sh("nvidia-smi", "--query-gpu=index,name,memory.total", "--format=csv,noheader").stdout.strip().splitlines()
if not gpus: stop("no GPU")
print(gpus, flush=True)
try: urls, ver = start_servers(LOGS, len(gpus))
except Exception as e: stop(f"server setup: {type(e).__name__}: {e}")

def post(u, path, body): return json.load(urllib.request.urlopen(urllib.request.Request(u + path, json.dumps(body).encode()), timeout=900))
def ps(u): return json.load(urllib.request.urlopen(u + "/api/ps", timeout=30))["models"]
def load(ctx):   # weights only (empty prompt); True if at least 99% of the model sits on each GPU
    ok = True
    for u in urls:
        post(u, "/api/generate", {"model": MODEL, "keep_alive": "12h", "options": {**OPTIONS, "num_ctx": ctx}})
        st = ps(u); log("server_state", url=u, num_ctx=ctx, ps=st); print(ctx, u, st, flush=True)
        ok &= bool(st) and st[0].get("size_vram", 0) >= 0.99 * st[0]["size"]
    return ok
for ctx in CTX_CHOICES:
    if load(ctx): OPTIONS["num_ctx"] = ctx; break
else: stop("model does not fit on the GPU")

# Sandbox self-check, run as the same low-privilege user the agent gets
netns = sh("unshare", "-n", "true").returncode == 0
boxes = Path("/tmp/boxes"); boxes.mkdir(); boxes.chmod(0o711)
make_box = lambda i: BOX(boxes, 20000 + i, netns)
def probe(b, code): return b.run(["python3", "-c", code], 20)
b = make_box(900); b.put({"x.txt": "x"})
net = "import socket\ntry:\n socket.create_connection(('%s',%d),4); print('OPEN')\nexcept OSError as e: print('blocked')"
checks = {
    "netns": netns, "whoami_uid": b.run(["id", "-u"], 10)[1].strip(),
    "internet": probe(b, net % ("1.1.1.1", 443))[1].strip(), "model_server": probe(b, net % ("127.0.0.1", 11434))[1].strip(),
    "read_logs_exit": b.run(["ls", str(LOGS)], 10)[0], "write_outside_exit": b.run(["touch", "/kaggle/working/x"], 10)[0],
    "own_dir_exit": b.run(["touch", "y"], 10)[0], "python": probe(b, "import sys; print(sys.version)")[1].strip(),
}
b.close()
log("environment", gpus=gpus, ollama=ver, checks=checks, platform=platform.platform(), input_sha256=FILES,
    settings={"model": MODEL, "options": OPTIONS, "think": THINK, "action_cap": ACTION_CAP, "call_cap": CALL_CAP, "seed": SEED,
              **PROMPTS})
print(json.dumps(checks, indent=1), flush=True)
if checks["internet"] != "blocked" or checks["whoami_uid"] != "20900" or checks["read_logs_exit"] == 0 or checks["own_dir_exit"] != 0:
    stop("sandbox self-check failed")

