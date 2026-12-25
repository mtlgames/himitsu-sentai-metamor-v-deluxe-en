"""One-command check, run by the pre-commit hook: lint, box gate, and every test file. Exit code gates the commit."""
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def run(cmd):
    return subprocess.run([sys.executable, "-X", "utf8", *cmd], cwd=ROOT, capture_output=True,
                          text=True, encoding="utf-8", errors="replace")


if __name__ == "__main__":
    jobs = [
        ("batches.py lint", ["tools/batches.py", "lint"]),
        ("boxtext.py", ["tools/boxtext.py"]),
        *((p.name, ["-m", "pytest", "-q", str(p)]) for p in sorted((ROOT / "tests").glob("test_*.py"))),
    ]
    with ThreadPoolExecutor(4) as pool:
        results = list(pool.map(lambda j: run(j[1]), jobs))
    for (name, _), r in zip(jobs, results):
        lines = r.stdout.strip().splitlines()
        print(name, lines[-1] if not r.returncode and lines else "\n" + r.stdout + r.stderr)
    sys.exit(any(r.returncode for r in results))
