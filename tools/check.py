"""The repo's one-command check (pre-commit runs it): every unit test, then the script lint once a script exists.

    python -X utf8 tools/check.py

Keep it under ~60 s; emulator runs belong in tools/smoke.py and the QA tools."""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def main():
    jobs = [[sys.executable, "-X", "utf8", "-m", "unittest", f"tests.{p.stem}"]
            for p in sorted((ROOT / "tests").glob("test_*.py"))]
    if (ROOT / "tools/batches.py").exists():
        jobs.append([sys.executable, "-X", "utf8", "tools/batches.py", "check"])
    procs = [(j, subprocess.Popen(j, cwd=ROOT)) for j in jobs]
    bad = [j for j, p in procs if p.wait() != 0]
    for j in bad:
        print("check FAILED:", " ".join(j[3:]))
    if not bad:
        print("check ok")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
