"""The repo's one-command check (pre-commit runs it): every unit test, the strict script lint, and a fresh English build
checked against the original disc (tools/verify.py).

    python -X utf8 tools/check.py

Needs the disc in rom/ and the proof shots docs/boxes.tsv names (tools/debug/regen.py, tools/marker_gate.py,
tools/box_shots.py). Keep it under ~90 s; emulator runs belong in tools/smoke.py and the QA tools."""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def main():
    py = [sys.executable, "-X", "utf8"]
    jobs = [py + ["-m", "unittest", f"tests.{p.stem}"] for p in sorted((ROOT / "tests").glob("test_*.py"))]
    jobs += [py + ["tools/batches.py", "lint"], py + ["tools/verify.py", "--fresh"]]
    # the tests and the verify run share work/disc: unpack it before they start side by side
    subprocess.run(py + ["tools/unpack.py"], cwd=ROOT, check=True, stdout=subprocess.DEVNULL)
    procs = [(j, subprocess.Popen(j, cwd=ROOT)) for j in jobs]
    bad = [j for j, p in procs if p.wait() != 0]
    for j in bad:
        print("check FAILED:", " ".join(j[3:]))
    if not bad:
        print("check ok")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
