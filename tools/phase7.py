"""Phase 7 gate: the English builds with everything inserted, tools/verify.py finds only planned changes, the script's
own text, no Japanese and no row over its box, the disc boots, the script and the graphics pass lint, and docs/polish.md
is fully ticked.

    python -X utf8 tools/phase7.py"""
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PY = [sys.executable, "-X", "utf8"]
# check.py: unit tests, strict lint, a fresh build through tools/verify.py
STEPS = [["tools/check.py"], ["tools/gfx.py", "--check"], ["tools/movie.py", "--check"]]


def polish():
    text = (ROOT / "docs" / "polish.md").read_text(encoding="utf-8")
    boxes = re.findall(r"^\s*- \[(.)\]", text, re.M)
    left = boxes.count(" ")
    return [] if boxes and not left else [f"docs/polish.md: {left} of {len(boxes)} items not ticked"]


def step(title, problems):
    print(f"[{'FAILED' if problems else 'ok'}] {title}" + "".join(f"\n{p}" for p in problems), flush=True)
    return bool(problems)


def command(args):
    run = subprocess.run(PY + args, cwd=ROOT, capture_output=True, text=True, encoding="utf-8")
    return step(" ".join(args), [] if run.returncode == 0 else [(run.stdout + run.stderr).strip()[-2000:]])


def main():
    failed = sum(command(args) for args in STEPS)
    failed += step("docs/polish.md is fully ticked", polish())
    if command(["build.py"]):
        return 1
    failed += command(["tools/verify.py"])  # the disc that was just built
    failed += command(["tools/smoke.py"])
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
