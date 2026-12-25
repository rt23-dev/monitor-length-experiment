"""Block commits that contain API keys. Scans staged content; prints file:line only, never the match."""
import os, re, subprocess, sys

PATTERNS = {
    "google": r"AIza[0-9A-Za-z_\-]{30,}", "google_auth": r"\bAQ\.[0-9A-Za-z_\-]{20,}",
    "openai/openrouter/anthropic": r"\bsk-[0-9A-Za-z_\-]{20,}", "groq": r"\bgsk_[0-9A-Za-z]{20,}",
    "huggingface": r"\bhf_[0-9A-Za-z]{20,}", "nvidia": r"\bnvapi-[0-9A-Za-z_\-]{20,}",
    "github": r"\b(gh[pousr]_[0-9A-Za-z]{30,}|github_pat_[0-9A-Za-z_]{30,})",
    "kaggle": r"\bKGAT_[0-9A-Za-z]{16,}|\"key\"\s*:\s*\"[0-9a-f]{32}\"",
    "private_key": r"-----BEGIN [A-Z ]*PRIVATE KEY-----",
    "generic": r"(?i)(api[_-]?key|secret|token)\s*[=:]\s*['\"][0-9A-Za-z_\-\.]{24,}['\"]",
}
BAD_NAMES = re.compile(r"(^|/)(\.env(\..*)?|kaggle\.json|.*\.(key|pem))$")

def git(*a):
    return subprocess.run(["git", *a], capture_output=True, check=True).stdout

def main():
    # Also match the literal value of any key currently set in the environment.
    live = [v.encode() for k, v in os.environ.items()
            if re.search(r"(KEY|TOKEN|SECRET)$", k) and len(v) >= 16]
    hits = []
    for f in filter(None, git("diff", "--cached", "--name-only", "-z", "--diff-filter=ACMR").decode().split("\0")):
        if BAD_NAMES.search(f):
            hits.append(f"{f}: forbidden filename")
        for n, line in enumerate(git("show", f":{f}").split(b"\n"), 1):
            text = line.decode("utf-8", "replace")
            hits += [f"{f}:{n}: {name}" for name, p in PATTERNS.items() if re.search(p, text)]
            if any(v in line for v in live):
                hits.append(f"{f}:{n}: value of a live environment key")
    if hits:
        print("COMMIT BLOCKED, possible secrets:", *hits, sep="\n  ")
    return bool(hits)

if __name__ == "__main__":
    sys.exit(main())
