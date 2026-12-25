# Probe: is a GPU granted, is internet off, do the sandbox primitives work? No model, no agent.
import os, shutil, subprocess, sys
def sh(c): r = subprocess.run(c, shell=True, capture_output=True, text=True); return (r.stdout + r.stderr).strip()[:600], r.returncode
for c in ("nvidia-smi --query-gpu=name,memory.total,driver_version --format=csv,noheader", "id", "uname -a", "df -h /tmp /kaggle/working",
          "unshare -n true", "setpriv --reuid=20000 --regid=20000 --clear-groups --no-new-privs id",
          "unshare -n setpriv --reuid=20000 --regid=20000 --clear-groups --no-new-privs python3 -c 'print(1+1)'",
          "python3 -c \"import socket; socket.create_connection(('1.1.1.1',443),4)\" 2>&1 | tail -1", "which zstd curl bash ollama", "ls /kaggle/input"):
    print("$", c, "\n ", *sh(c), flush=True)
print("python", sys.version, "zstandard", bool(__import__("importlib.util").util.find_spec("zstandard")))
