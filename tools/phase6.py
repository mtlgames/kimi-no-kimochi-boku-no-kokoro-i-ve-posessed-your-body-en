"""Phase 6 gate: the whole script passes lint, every story chapter has a current ok/fixed verdict, every surveyed image is
redrawn and fits.

    python -X utf8 tools/phase6.py"""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
STEPS = [
    ["tools/batches.py", "lint"],
    ["tools/batches.py", "check"],
    ["tools/gfx.py", "--check"],
    ["tools/skill.py", "qa_gate.py", "check", "work/qa/story/manifest.tsv", "work/qa/story/verdicts"],
]


def main():
    runs = [subprocess.Popen([sys.executable, "-X", "utf8", *step], cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                             text=True, encoding="utf-8") for step in STEPS]
    failed = 0
    for step, run in zip(STEPS, runs, strict=True):
        out = run.communicate()[0].strip()
        failed += run.returncode != 0
        print(f"[{'ok' if run.returncode == 0 else 'FAILED'}] {' '.join(step)}\n{out}\n")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
