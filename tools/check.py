"""One-command check, run by the pre-commit hook: every test file, side by side. Exit code gates the commit."""
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def run(path):
    return subprocess.run([sys.executable, "-X", "utf8", "-m", "pytest", "-q", str(path)], cwd=ROOT, capture_output=True,
                          text=True, encoding="utf-8", errors="replace")


if __name__ == "__main__":
    files = sorted((ROOT / "tests").glob("test_*.py"))
    with ThreadPoolExecutor(4) as pool:
        results = list(pool.map(run, files))
    for path, r in zip(files, results):
        print(path.name, r.stdout.strip().splitlines()[-1] if not r.returncode else "\n" + r.stdout + r.stderr)
    sys.exit(any(r.returncode for r in results))
