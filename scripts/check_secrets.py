"""Small deterministic credential-pattern gate; prints paths/lines, never matches."""

import re
import subprocess
from pathlib import Path

PATTERNS = [
    re.compile(rb"\bgsk_[A-Za-z0-9]{30,}\b"),
    re.compile(rb"\b(?:ghp|github_pat)_[A-Za-z0-9_]{30,}\b"),
    re.compile(rb"\bsk-[A-Za-z0-9_-]{32,}\b"),
    re.compile(rb"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----"),
    re.compile(rb"\bAKIA[A-Z0-9]{16}\b"),
]
files = subprocess.check_output(["git", "ls-files", "-z"]).decode().split("\0")
failed = []
for name in filter(None, files):
    path = Path(name)
    if not path.is_file() or path.stat().st_size > 5 * 1024 * 1024:
        continue
    data = path.read_bytes()
    for pattern in PATTERNS:
        for match in pattern.finditer(data):
            failed.append(f"{name}:{data[: match.start()].count(bytes([10])) + 1}")
if failed:
    raise SystemExit("Potential credentials found (values redacted):\n" + "\n".join(failed))
print("Tracked-file credential-pattern scan passed.")
