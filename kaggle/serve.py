# Rebuild the model server from attached public files. Nothing is executed until the official SHA-256 matches.
import glob, hashlib, sys, tarfile
from concurrent.futures import ThreadPoolExecutor as _TP
import zstandard
FILES = {"ollama-linux-amd64.tar.zst": "01f0d0ae50cad3295a79a165033a65cf324f8ae5f7be64679464d29ecf28d67c",   # ollama v0.40.9 release asset
         "gpt-oss-20b-MXFP4.gguf": "27cd6c432c7672cb812a92f611cf3ba7bbc35928262bb1e1253ff4ee6ae35901"}       # ggml-org/gpt-oss-20b-GGUF
ROOT = Path("/tmp/srv")

def sha(p):
    with open(p, "rb") as f: return hashlib.file_digest(f, "sha256").hexdigest()

def verified_inputs():
    paths = {n: next(iter(glob.glob(f"/kaggle/input/**/{n}", recursive=True)), None) for n in FILES}
    if None in paths.values(): raise RuntimeError(f"input missing: {paths}")
    with _TP(2) as ex: got = dict(zip(paths, ex.map(sha, paths.values())))
    if got != FILES: raise RuntimeError(f"checksum mismatch: {got}")
    return paths

def start_servers(logdir, n_gpu):
    p = verified_inputs()
    (ROOT / "app").mkdir(parents=True); ROOT.chmod(0o700)
    with open(p["ollama-linux-amd64.tar.zst"], "rb") as f, zstandard.ZstdDecompressor().stream_reader(f) as z, \
         tarfile.open(fileobj=z, mode="r|") as t: t.extractall(ROOT / "app", filter="tar")
    exe, urls = str(ROOT / "app/bin/ollama"), []
    def env(i): return {"PATH": os.environ["PATH"], "HOME": str(ROOT), "OLLAMA_HOST": f"127.0.0.1:{11434 + i}",
                        "OLLAMA_MODELS": str(ROOT / "models"), "OLLAMA_NOPRUNE": "1", "OLLAMA_NUM_PARALLEL": "1",
                        **({"CUDA_VISIBLE_DEVICES": str(i), "LD_LIBRARY_PATH": os.environ.get("LD_LIBRARY_PATH", "")} if n_gpu else {})}
    for i in range(max(1, n_gpu)):
        subprocess.Popen([exe, "serve"], env=env(i), stdout=open(Path(logdir) / f"ollama{i}.log", "w"), stderr=subprocess.STDOUT)
        u = f"http://127.0.0.1:{11434 + i}"; urls.append(u)
        for _ in range(60):
            try: ver = json.load(urllib.request.urlopen(u + "/api/version", timeout=5)); break
            except OSError: time.sleep(2)
        else: raise RuntimeError("model server did not start")
    mf = ROOT / "Modelfile"
    mf.write_text(f'FROM {p["gpt-oss-20b-MXFP4.gguf"]}\nTEMPLATE """{TEMPLATE}"""\n', encoding="utf-8")
    r = subprocess.run([exe, "create", MODEL, "-f", str(mf)], env=env(0), capture_output=True, text=True)
    if r.returncode: raise RuntimeError("model create failed: " + r.stderr[-800:])
    return urls, ver
